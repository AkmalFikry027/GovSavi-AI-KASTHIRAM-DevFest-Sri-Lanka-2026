"""HTTP integration using test-only routes and a mocked official SDK boundary."""

import asyncio
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from types import SimpleNamespace
from typing import Annotated
from unittest.mock import Mock
from uuid import UUID, uuid4

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from firebase_admin import auth, exceptions

from app.core.config import Settings, get_settings
from app.core.exceptions import ServiceUnavailableError
from app.core.logging import configure_logging, current_request_id
from app.integrations.gemini.provider import get_gemini_provider
from app.main import create_app
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.auth.service import FirebaseTokenVerifier
from app.shared.dependencies.authentication import (
    get_token_verifier,
    optional_authentication,
    required_authentication,
)
from tests.auth_fixtures import NOW, PROJECT, SENSITIVE, TOKEN, claims


@pytest.fixture
def harness(monkeypatch):
    settings = Settings(_env_file=None, firebase_project_id=PROJECT)
    stream = StringIO()
    logger = configure_logging(settings, stream=stream, logger_name=f"govsavi.auth-test.{uuid4()}")
    monkeypatch.setattr("app.main.configure_logging", lambda *args, **kwargs: logger)
    application = create_app(settings)
    app = SimpleNamespace(project_id=PROJECT)
    get_app = Mock(return_value=app)
    monkeypatch.setattr(application.state.firebase_provider, "get_app", get_app)
    sdk = Mock(return_value=claims())
    monkeypatch.setattr(auth, "verify_id_token", sdk)
    application.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(
        application.state.firebase_provider, clock=lambda: NOW
    )

    @application.get("/test-required")
    async def protected(
        principal: Annotated[AuthenticatedPrincipal, Depends(required_authentication)],
    ):
        await asyncio.sleep(0)
        return {
            "uid": principal.firebase_uid,
            "request_id": current_request_id(),
            "endpoint_thread": threading.get_ident(),
        }

    @application.get("/test-optional")
    def optional(
        principal: Annotated[AuthenticatedPrincipal | None, Depends(optional_authentication)],
    ):
        return {"guest": principal is None}

    with TestClient(application, raise_server_exceptions=False) as client:
        yield client, sdk, get_app, stream, application


def test_required_absent_and_optional_guest_are_lazy(harness):
    client, sdk, get_app, _, _ = harness
    assert client.get("/test-optional").json() == {"guest": True}
    response = client.get("/test-required")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"
    assert response.json()["request_id"] == response.headers["x-request-id"]
    UUID(response.headers["x-request-id"])
    sdk.assert_not_called()
    get_app.assert_not_called()


def test_voice_transcription_requires_firebase_authentication(harness):
    client, sdk, get_app, _, _ = harness
    response = client.post(
        "/api/v1/voice/transcriptions",
        files={"file": ("synthetic.wav", b"synthetic", "audio/wav")},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"
    sdk.assert_not_called()
    get_app.assert_not_called()


def test_voice_transcription_requires_consent_before_provider_call(harness):
    client, sdk, _, _, application = harness
    provider_calls = []

    class FakeVoiceProvider:
        async def transcribe_audio(self, _audio):
            provider_calls.append(True)
            return "synthetic transcript"

    application.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None,
        app_env="development",
        voice_input_enabled=True,
        ai_provider_enabled=True,
    )
    application.dependency_overrides[get_gemini_provider] = lambda: FakeVoiceProvider()
    response = client.post(
        "/api/v1/voice/transcriptions",
        headers={"Authorization": "Bearer " + TOKEN},
        files={"file": ("synthetic.wav", b"synthetic", "audio/wav")},
    )
    assert response.status_code == 403
    assert provider_calls == []
    assert sdk.call_count == 1


def test_valid_required_optional_and_threadpool(harness):
    client, sdk, _, _, _ = harness
    threads = []

    def verify(*args, **kwargs):
        threads.append(threading.get_ident())
        return claims()

    sdk.side_effect = verify
    response = client.get("/test-required", headers={"Authorization": "Bearer " + TOKEN})
    assert response.status_code == 200
    assert response.json()["uid"] == "synthetic-subject"
    assert threads[0] != response.json()["endpoint_thread"]
    assert client.get("/test-optional", headers={"Authorization": "Bearer " + TOKEN}).json() == {
        "guest": False
    }
    assert sdk.call_count == 2


@pytest.mark.parametrize("route", ["/test-required", "/test-optional"])
@pytest.mark.parametrize(
    "headers",
    [
        {"Authorization": "Basic " + TOKEN},
        {"Authorization": "Bearer "},
        [("Authorization", "Bearer one"), ("Authorization", "Bearer two")],
    ],
)
def test_invalid_supplied_credentials_do_not_become_guest(harness, route, headers):
    client, sdk, get_app, _, _ = harness
    response = client.get(route, headers=headers)
    assert response.status_code == 401
    sdk.assert_not_called()
    get_app.assert_not_called()


@pytest.mark.parametrize("route", ["/test-required", "/test-optional"])
@pytest.mark.parametrize(
    "failure,expected",
    [
        (auth.InvalidIdTokenError(SENSITIVE), 401),
        (auth.RevokedIdTokenError(SENSITIVE), 401),
        (auth.UserDisabledError(SENSITIVE), 401),
        (auth.UserNotFoundError(SENSITIVE), 401),
        (auth.CertificateFetchError(SENSITIVE, cause=None), 503),
        (exceptions.UnavailableError(SENSITIVE), 503),
        (RuntimeError(SENSITIVE), 500),
    ],
)
def test_error_contract_and_privacy(harness, route, failure, expected):
    client, sdk, _, stream, _ = harness
    sdk.side_effect = failure
    response = client.get(route, headers={"Authorization": "Bearer " + TOKEN})
    assert response.status_code == expected
    assert response.json()["request_id"] == response.headers["x-request-id"]
    expected_code = {
        401: "AUTHENTICATION_REQUIRED",
        503: "SERVICE_UNAVAILABLE",
        500: "INTERNAL_ERROR",
    }[expected]
    assert response.json()["error"]["code"] == expected_code
    if expected == 401:
        assert response.headers["www-authenticate"] == "Bearer"
    for value in (TOKEN, SENSITIVE, "synthetic@example.invalid", "synthetic-subject"):
        assert value not in response.text and value not in stream.getvalue()


@pytest.mark.parametrize("route", ["/test-required", "/test-optional"])
def test_provider_outage_does_not_authenticate_or_grant_guest(harness, route):
    client, sdk, get_app, _, _ = harness
    get_app.side_effect = ServiceUnavailableError()
    assert client.get(route, headers={"Authorization": "Bearer " + TOKEN}).status_code == 503
    sdk.assert_not_called()


@pytest.mark.parametrize("source", ["query", "cookie", "body", "custom_header"])
def test_alternative_token_sources_cannot_authenticate(harness, source):
    client, sdk, get_app, stream, _ = harness
    options = {
        "query": {"params": {"access_token": TOKEN}},
        "cookie": {"headers": {"Cookie": "access_token=" + TOKEN}},
        "body": {"content": json.dumps({"id_token": TOKEN})},
        "custom_header": {"headers": {"X-Auth-Token": TOKEN}},
    }[source]
    response = client.request("GET", "/test-required", **options)
    assert response.status_code == 401
    sdk.assert_not_called()
    get_app.assert_not_called()
    assert TOKEN not in stream.getvalue() and TOKEN not in response.text


def test_health_remains_public_during_provider_failure(harness):
    client, sdk, get_app, _, _ = harness
    get_app.side_effect = ServiceUnavailableError()
    response = client.get("/api/v1/health", headers={"Authorization": "Bearer invalid"})
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "GovSavi", "version": "0.1.0"}
    sdk.assert_not_called()
    get_app.assert_not_called()


def test_concurrent_requests_keep_distinct_principals_and_request_ids(harness):
    client, sdk, _, stream, _ = harness
    sdk.side_effect = lambda token, **kwargs: claims(uid=token)
    tokens = ["synthetic-concurrent-a", "synthetic-concurrent-b"]

    def send(token):
        return client.get("/test-required", headers={"Authorization": "Bearer " + token})

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(send, tokens))
    assert [r.json()["uid"] for r in responses] == tokens
    ids = [r.headers["x-request-id"] for r in responses]
    assert len(set(ids)) == 2
    assert all(r.json()["request_id"] == r.headers["x-request-id"] for r in responses)
    logs = [json.loads(line) for line in stream.getvalue().splitlines()]
    assert {log["request_id"] for log in logs} == set(ids)
    assert all(token not in stream.getvalue() for token in tokens)


def test_dependency_factory_reuses_given_provider(harness):
    _, _, get_app, _, application = harness
    service = get_token_verifier(application.state.firebase_provider)
    # Factory construction is lazy and merely retains the existing provider.
    assert service._provider is application.state.firebase_provider
    get_app.assert_not_called()


@pytest.mark.parametrize("key", ["access_token", "id_token", "token"])
def test_query_token_never_downgrades_to_optional_guest(harness, key):
    client, sdk, get_app, _, _ = harness
    assert client.get("/test-optional", params={key: TOKEN}).status_code == 401
    sdk.assert_not_called()
    get_app.assert_not_called()
