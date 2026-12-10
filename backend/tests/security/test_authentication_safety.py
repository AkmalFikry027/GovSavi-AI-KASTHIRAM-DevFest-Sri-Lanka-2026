"""Fail-closed environment, timestamp and credential-boundary checks."""

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from firebase_admin import auth

from app.core.config import Settings
from app.core.exceptions import AuthenticationRequiredError, ServiceUnavailableError
from app.integrations.firebase.provider import FirebaseAppProvider
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.auth.service import FirebaseTokenVerifier, require_recent_authentication
from tests.auth_fixtures import NOW, PROJECT, TOKEN, claims


@pytest.mark.parametrize(
    "settings,environment",
    [
        ({"app_env": "testing"}, {}),
        ({"firebase_auth_emulator_host": "127.0.0.1:9099"}, {}),
        ({}, {"FIREBASE_AUTH_EMULATOR_HOST": "127.0.0.1:9099"}),
        ({"app_env": "staging"}, {"FIREBASE_AUTH_EMULATOR_HOST": "127.0.0.1:9099"}),
        ({"app_env": "production"}, {"FIREBASE_AUTH_EMULATOR_HOST": "127.0.0.1:9099"}),
    ],
)
def test_environment_mismatch_never_reaches_sdk(monkeypatch, settings, environment):
    sdk = Mock()
    monkeypatch.setattr(auth, "verify_id_token", sdk)
    before = dict(environment)
    if settings.get("app_env") in {"staging", "production"}:
        settings = settings | {
            "ai_rate_limit_backend": "firestore",
            "api_rate_limit_backend": "firestore",
        }
    if settings.get("app_env") == "production":
        settings = settings | dict(
            google_cloud_project=PROJECT,
            catalog_storage_backend="firestore",
            demo_mode=False,
            allowed_origins=["https://example.invalid"],
            trusted_hosts=["example.invalid"],
            gemini_auth_mode="vertex_ai",
            google_cloud_location="synthetic-region",
        )
    config = Settings(_env_file=None, firebase_project_id=PROJECT, **settings)
    provider = FirebaseAppProvider(config, environ=environment)
    with pytest.raises(ServiceUnavailableError):
        FirebaseTokenVerifier(provider).verify(TOKEN)
    sdk.assert_not_called()
    assert environment == before  # The provider must not add SDK environment settings.


def test_missing_firebase_configuration_fails_closed(monkeypatch):
    sdk = Mock()
    monkeypatch.setattr(auth, "verify_id_token", sdk)
    provider = FirebaseAppProvider(Settings(_env_file=None, firebase_project_id=None), environ={})
    with pytest.raises(ServiceUnavailableError):
        FirebaseTokenVerifier(provider).verify(TOKEN)
    sdk.assert_not_called()


@pytest.mark.parametrize(
    "field,value",
    [
        ("auth_time", None),
        ("auth_time", NOW.replace(tzinfo=None)),
        ("auth_time", NOW + timedelta(seconds=1)),
    ],
)
def test_recent_helper_revalidates_malformed_snapshots(field, value):
    fields = dict(
        firebase_uid="synthetic",
        issued_at=NOW,
        expires_at=NOW + timedelta(hours=1),
        auth_time=NOW,
        sign_in_provider="password",
    )
    fields[field] = value
    # Simulate an unsafe trusted-copy caller; helper must reject malformed state.
    principal = AuthenticatedPrincipal.model_construct(**fields)
    with pytest.raises(AuthenticationRequiredError):
        require_recent_authentication(principal, clock=lambda: NOW)


def test_recent_helper_rejects_missing_authentication_timestamp():
    principal = AuthenticatedPrincipal.model_construct(
        firebase_uid="synthetic",
        issued_at=NOW,
        expires_at=NOW + timedelta(hours=1),
        sign_in_provider="password",
    )
    with pytest.raises(AuthenticationRequiredError):
        require_recent_authentication(principal, clock=lambda: NOW)


@pytest.mark.parametrize("payload", [None, [], {}, "unverified-claims"])
def test_invalid_sdk_result_fails_closed(monkeypatch, payload):
    sdk = Mock(return_value=payload)
    monkeypatch.setattr(auth, "verify_id_token", sdk)
    provider = Mock()
    provider.get_app.return_value = SimpleNamespace(project_id=PROJECT)
    with pytest.raises(AuthenticationRequiredError):
        FirebaseTokenVerifier(provider, clock=lambda: NOW).verify(TOKEN)


def test_emulator_configuration_is_rechecked_on_each_provider_use(monkeypatch):
    environment = {"FIREBASE_AUTH_EMULATOR_HOST": "127.0.0.1:9099"}
    settings = Settings(
        _env_file=None,
        app_env="testing",
        firebase_project_id=PROJECT,
        firebase_auth_emulator_host="127.0.0.1:9099",
    )
    firebase_app = SimpleNamespace(project_id=PROJECT)
    admin = Mock()
    admin.get_app.return_value = firebase_app
    provider = FirebaseAppProvider(
        settings, sdk=admin, credential_factory=lambda: object(), environ=environment
    )
    sdk = Mock(return_value=claims())
    monkeypatch.setattr(auth, "verify_id_token", sdk)
    verifier = FirebaseTokenVerifier(provider, clock=lambda: NOW)
    verifier.verify(TOKEN)
    environment.clear()  # External configuration corruption, not runtime code behavior.
    with pytest.raises(ServiceUnavailableError):
        verifier.verify(TOKEN)
    assert sdk.call_count == 1
