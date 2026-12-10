"""Pure mocked SDK verification tests, not proof of Firebase cryptography."""

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from firebase_admin import auth, exceptions
from google.auth.exceptions import RefreshError
from pydantic import ValidationError
from starlette.requests import Request

from app.core.exceptions import AuthenticationRequiredError, ServiceUnavailableError
from app.integrations.firebase.verification import verify_firebase_id_token
from app.modules.auth.bearer import MAX_ID_TOKEN_BYTES, extract_bearer_token
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.auth.service import FirebaseTokenVerifier, require_recent_authentication
from tests.auth_fixtures import NOW, PROJECT, SENSITIVE, TOKEN, claims


def request(headers=(), query=b""):
    return Request({"type": "http", "headers": list(headers), "query_string": query})


@pytest.mark.parametrize("value", ["Bearer " + TOKEN, "bearer " + TOKEN, "BEARER  " + TOKEN])
def test_valid_bearer(value):
    assert extract_bearer_token(request([(b"authorization", value.encode())])) == TOKEN


def test_missing_bearer():
    assert extract_bearer_token(request()) is None


@pytest.mark.parametrize(
    "value",
    [
        "",
        "Bearer",
        "Bearer ",
        "Basic synthetic",
        " Bearer x",
        "Bearer x ",
        "Bearer x,y",
        "Bearer x y",
        "Bearer\tx",
        "Bearer x\ny",
        "Bearer x\ry",
        "Bearer \u00e9",
        "Bearer " + "x" * (MAX_ID_TOKEN_BYTES + 1),
    ],
)
def test_malformed_bearer(value):
    with pytest.raises(AuthenticationRequiredError) as error:
        extract_bearer_token(request([(b"authorization", value.encode("latin-1"))]))
    assert error.value.args == ("Authentication is required.",)


def test_duplicate_headers_and_maximum_boundary():
    with pytest.raises(AuthenticationRequiredError):
        extract_bearer_token(
            request([(b"authorization", b"Bearer one"), (b"authorization", b"Bearer two")])
        )
    token = "x" * MAX_ID_TOKEN_BYTES
    assert (
        extract_bearer_token(request([(b"authorization", ("Bearer " + token).encode())])) == token
    )


@pytest.fixture
def verifier(monkeypatch):
    app = SimpleNamespace(project_id=PROJECT)
    provider = Mock()
    provider.get_app.return_value = app
    verify = Mock(return_value=claims())
    monkeypatch.setattr(auth, "verify_id_token", verify)
    return FirebaseTokenVerifier(provider, clock=lambda: NOW), verify, app


def test_success_uses_same_app_and_revocation_each_time(verifier):
    service, sdk, app = verifier
    principal = service.verify(TOKEN)
    assert principal.firebase_uid == "synthetic-subject"
    assert principal.auth_time == principal.issued_at == NOW
    assert principal.expires_at == NOW + timedelta(hours=1)
    sdk.assert_called_once_with(TOKEN, app=app, check_revoked=True, clock_skew_seconds=0)
    service.verify(TOKEN)
    assert sdk.call_count == 2
    assert set(principal.model_dump()) == {
        "firebase_uid",
        "issued_at",
        "expires_at",
        "auth_time",
        "sign_in_provider",
    }
    assert TOKEN not in repr(principal) and "synthetic-subject" not in repr(principal)
    with pytest.raises(ValidationError):
        principal.firebase_uid = "different-subject"


@pytest.mark.parametrize(
    "exception",
    [
        auth.InvalidIdTokenError,
        auth.ExpiredIdTokenError,
        auth.RevokedIdTokenError,
        auth.UserDisabledError,
        auth.UserNotFoundError,
    ],
)
def test_sdk_credentials_rejected(verifier, exception):
    service, sdk, _ = verifier
    sdk.side_effect = (
        exception(SENSITIVE, cause=None)
        if exception in (auth.ExpiredIdTokenError, auth.CertificateFetchError)
        else exception(SENSITIVE)
    )
    with pytest.raises(AuthenticationRequiredError) as error:
        service.verify(TOKEN)
    assert str(error.value) == "Authentication is required."
    assert error.value.__cause__ is None


@pytest.mark.parametrize(
    "exception",
    [
        auth.CertificateFetchError,
        exceptions.UnavailableError,
        exceptions.DeadlineExceededError,
        exceptions.PermissionDeniedError,
        exceptions.InternalError,
        exceptions.UnknownError,
        RefreshError,
    ],
)
def test_sdk_infrastructure_failure(verifier, exception):
    service, sdk, _ = verifier
    sdk.side_effect = (
        exception(SENSITIVE, cause=None)
        if exception in (auth.ExpiredIdTokenError, auth.CertificateFetchError)
        else exception(SENSITIVE)
    )
    with pytest.raises(ServiceUnavailableError) as error:
        service.verify(TOKEN)
    assert str(error.value) == "The service is temporarily unavailable."


def test_programming_error_not_disguised(verifier):
    service, sdk, _ = verifier
    sdk.side_effect = RuntimeError(SENSITIVE)
    with pytest.raises(RuntimeError):
        service.verify(TOKEN)


def test_provider_failure_never_calls_sdk():
    provider = Mock()
    provider.get_app.side_effect = ServiceUnavailableError()
    with pytest.raises(ServiceUnavailableError):
        FirebaseTokenVerifier(provider).verify(TOKEN)


@pytest.mark.parametrize(
    "field", ["uid", "sub", "iat", "exp", "auth_time", "aud", "iss", "firebase"]
)
def test_missing_claim(verifier, field):
    service, sdk, _ = verifier
    data = claims()
    del data[field]
    sdk.return_value = data
    with pytest.raises(AuthenticationRequiredError):
        service.verify(TOKEN)


@pytest.mark.parametrize(
    "field,value",
    [
        ("uid", 123),
        ("uid", ""),
        ("uid", "x" * 129),
        ("sub", "different-subject"),
        ("aud", "wrong-project"),
        ("aud", [PROJECT]),
        ("iss", "wrong-issuer"),
        ("firebase", {}),
        ("firebase", None),
        ("firebase", {"sign_in_provider": "custom"}),
        ("firebase", {"sign_in_provider": "password", "tenant": "unsupported"}),
    ],
)
def test_invalid_claim_context(verifier, field, value):
    service, sdk, _ = verifier
    sdk.return_value = claims() | {field: value}
    with pytest.raises(AuthenticationRequiredError):
        service.verify(TOKEN)


@pytest.mark.parametrize("field", ["iat", "exp", "auth_time"])
@pytest.mark.parametrize("value", [None, True, "123", 1.5, -1, 10**100])
def test_invalid_numeric_dates(verifier, field, value):
    service, sdk, _ = verifier
    sdk.return_value = claims() | {field: value}
    with pytest.raises(AuthenticationRequiredError):
        service.verify(TOKEN)


@pytest.mark.parametrize(
    "changes",
    [
        {"exp": int(NOW.timestamp())},
        {"iat": int(NOW.timestamp()) + 1},
        {"auth_time": int(NOW.timestamp()) + 1},
        {"iat": int(NOW.timestamp()) - 1},
    ],
)
def test_timestamp_consistency_and_expiry(verifier, changes):
    service, sdk, _ = verifier
    sdk.return_value = claims() | changes
    with pytest.raises(AuthenticationRequiredError):
        service.verify(TOKEN)


@pytest.mark.parametrize(
    "seconds,accepted", [(0, True), (299, True), (300, True), (301, False), (-1, False)]
)
def test_recent_authentication_boundary(seconds, accepted):
    principal = (
        AuthenticatedPrincipal(
            firebase_uid="synthetic",
            issued_at=NOW,
            expires_at=NOW + timedelta(hours=1),
            auth_time=NOW - timedelta(seconds=seconds),
            sign_in_provider="password",
        )
        if seconds >= 0
        else AuthenticatedPrincipal(
            firebase_uid="synthetic",
            issued_at=NOW + timedelta(seconds=1),
            expires_at=NOW + timedelta(hours=1),
            auth_time=NOW + timedelta(seconds=1),
            sign_in_provider="password",
        )
    )
    if accepted:
        assert require_recent_authentication(principal, clock=lambda: NOW) == principal
    else:
        with pytest.raises(AuthenticationRequiredError):
            require_recent_authentication(principal, clock=lambda: NOW)


def test_refresh_is_not_reauthentication(verifier):
    service, sdk, _ = verifier
    sdk.return_value = claims() | {"auth_time": int(NOW.timestamp()) - 3600}
    principal = service.verify(TOKEN)
    assert principal.issued_at == NOW
    with pytest.raises(AuthenticationRequiredError):
        require_recent_authentication(principal, clock=lambda: NOW)


def test_expired_principal_cannot_be_recent(verifier):
    service, _, _ = verifier
    principal = service.verify(TOKEN)
    with pytest.raises(AuthenticationRequiredError):
        require_recent_authentication(principal, clock=lambda: NOW + timedelta(hours=1))


def test_sdk_adapter_passes_only_verified_result(monkeypatch):
    app = SimpleNamespace(project_id=PROJECT)
    monkeypatch.setattr(auth, "verify_id_token", lambda *args, **kwargs: claims())
    assert verify_firebase_id_token(TOKEN, app=app)["uid"] == "synthetic-subject"


@pytest.mark.parametrize(
    "token", ["", " ", "contains space", "x,y", "x" * (MAX_ID_TOKEN_BYTES + 1)]
)
def test_direct_service_calls_reject_malformed_values(verifier, token):
    service, sdk, _ = verifier
    with pytest.raises(AuthenticationRequiredError):
        service.verify(token)
    sdk.assert_not_called()


def test_five_minute_boundary_has_no_extension(verifier):
    service, _, _ = verifier
    principal = service.verify(TOKEN)
    with pytest.raises(AuthenticationRequiredError):
        require_recent_authentication(
            principal, clock=lambda: NOW + timedelta(minutes=5, microseconds=1)
        )
