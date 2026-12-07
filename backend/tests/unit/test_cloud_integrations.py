"""Tests for lazy, isolated cloud client providers."""

from collections.abc import Mapping
from dataclasses import dataclass
from io import StringIO
from typing import Annotated
from uuid import uuid4

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError
from app.core.logging import configure_logging
from app.db import FirestoreClientProvider, get_firestore_provider
from app.integrations.firebase import FirebaseAppProvider, get_firebase_provider
from app.integrations.firebase.provider import FirebaseApp
from app.integrations.gemini import GeminiProvider, get_gemini_provider
from app.main import create_app

SENSITIVE_SDK_MESSAGE = "synthetic-sdk-secret-message"
SYNTHETIC_PROJECT = "demo-govsavi"


@dataclass
class _FakeFirebaseApp:
    project_id: str


class _FakeFirebaseAdmin:
    def __init__(self) -> None:
        self.apps: dict[str, _FakeFirebaseApp] = {}
        self.initialized: list[tuple[object, Mapping[str, object], str]] = []

    def get_app(self, name: str) -> FirebaseApp:
        try:
            return self.apps[name]
        except KeyError:
            raise ValueError("app not found") from None

    def initialize_app(
        self,
        credential: object,
        options: Mapping[str, object],
        name: str,
    ) -> FirebaseApp:
        if name in self.apps:
            raise ValueError("app already exists")
        project_id = options.get("projectId")
        if not isinstance(project_id, str):
            raise ValueError("project ID missing")
        self.initialized.append((credential, options, name))
        app = _FakeFirebaseApp(project_id)
        self.apps[name] = app
        return app


def _settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "_env_file": None,
        "firebase_project_id": SYNTHETIC_PROJECT,
        "google_cloud_project": SYNTHETIC_PROJECT,
        "app_env": "development",
    }
    values.update(overrides)
    return Settings(**values)


def test_application_startup_and_health_need_no_cloud_credentials() -> None:
    application = create_app()

    response = TestClient(application).get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "GovSavi", "version": "0.1.0"}


def test_firebase_provider_is_lazy_and_reuses_initialized_app() -> None:
    sdk = _FakeFirebaseAdmin()
    credential_factory_calls = 0

    def credentials() -> str:
        nonlocal credential_factory_calls
        credential_factory_calls += 1
        return "synthetic-adc-credential"

    settings = _settings(firebase_auth_emulator_host="127.0.0.1:9099")
    environment = {"FIREBASE_AUTH_EMULATOR_HOST": "127.0.0.1:9099"}
    provider = FirebaseAppProvider(
        settings,
        sdk=sdk,
        credential_factory=credentials,
        environ=environment,
    )
    assert sdk.initialized == []
    assert credential_factory_calls == 0

    first_app = provider.get_app()
    second_provider = FirebaseAppProvider(
        settings,
        sdk=sdk,
        credential_factory=credentials,
        environ=environment,
    )
    second_app = second_provider.get_app()

    assert first_app is second_app
    assert len(sdk.initialized) == 1
    assert credential_factory_calls == 1
    assert sdk.initialized[0][1] == {"projectId": SYNTHETIC_PROJECT}
    assert environment["FIREBASE_AUTH_EMULATOR_HOST"] == "127.0.0.1:9099"


def test_firebase_testing_requires_explicit_emulator_and_never_uses_adc() -> None:
    sdk = _FakeFirebaseAdmin()
    provider = FirebaseAppProvider(
        _settings(app_env="testing"),
        sdk=sdk,
        credential_factory=lambda: pytest.fail("ADC must not be used"),
        environ={},
    )

    with pytest.raises(ServiceUnavailableError):
        provider.get_app()

    assert sdk.initialized == []


def test_firebase_provider_rejects_conflicting_emulator_environment() -> None:
    sdk = _FakeFirebaseAdmin()
    provider = FirebaseAppProvider(
        _settings(firebase_auth_emulator_host="127.0.0.1:9099"),
        sdk=sdk,
        credential_factory=lambda: "synthetic-credential",
        environ={"FIREBASE_AUTH_EMULATOR_HOST": "127.0.0.1:9199"},
    )

    with pytest.raises(ServiceUnavailableError):
        provider.get_app()

    assert sdk.initialized == []


def test_firebase_initialization_errors_are_mapped_without_sdk_details() -> None:
    class _FailingFirebaseAdmin(_FakeFirebaseAdmin):
        def initialize_app(
            self,
            credential: object,
            options: Mapping[str, object],
            name: str,
        ) -> FirebaseApp:
            raise RuntimeError(SENSITIVE_SDK_MESSAGE)

    provider = FirebaseAppProvider(
        _settings(firebase_auth_emulator_host="127.0.0.1:9099"),
        sdk=_FailingFirebaseAdmin(),
        credential_factory=lambda: "synthetic-credential",
        environ={},
    )

    with pytest.raises(ServiceUnavailableError) as error:
        provider.get_app()

    assert SENSITIVE_SDK_MESSAGE not in str(error.value)


def test_firestore_uses_explicit_project_database_and_emulator() -> None:
    client = _FakeClosableClient()
    calls: list[dict[str, object]] = []

    def client_factory(**options: object) -> _FakeClosableClient:
        calls.append(options)
        return client

    settings = _settings(
        app_env="testing",
        firestore_database_id="synthetic-database",
        firestore_emulator_host="127.0.0.1:8080",
    )
    environment = {"FIRESTORE_EMULATOR_HOST": "127.0.0.1:8080"}
    provider = FirestoreClientProvider(
        settings,
        client_factory=client_factory,
        environ=environment,
    )
    assert calls == []

    first_client = provider.get_client()
    second_client = provider.get_client()
    provider.close()
    provider.close()

    assert first_client is second_client is client
    assert calls[0]["project"] == SYNTHETIC_PROJECT
    assert calls[0]["database"] == "synthetic-database"
    assert calls[0]["credentials"].__class__.__name__ == "AnonymousCredentials"
    assert environment["FIRESTORE_EMULATOR_HOST"] == "127.0.0.1:8080"
    assert client.close_count == 1


def test_firestore_default_client_factory_constructs_with_emulator_settings() -> None:
    provider = FirestoreClientProvider(
        _settings(
            app_env="testing",
            firestore_emulator_host="127.0.0.1:8080",
        ),
        environ={"FIRESTORE_EMULATOR_HOST": "127.0.0.1:8080"},
    )

    client = provider.get_client()
    assert client.__class__.__name__ == "Client"
    provider.close()


class _FakeClosableClient:
    def __init__(self) -> None:
        self.close_count = 0

    def close(self) -> None:
        self.close_count += 1


def test_firestore_testing_without_emulator_fails_before_client_creation() -> None:
    factory_calls = 0

    def client_factory(**_options: object) -> _FakeClosableClient:
        nonlocal factory_calls
        factory_calls += 1
        return _FakeClosableClient()

    provider = FirestoreClientProvider(
        _settings(app_env="testing"),
        client_factory=client_factory,
        credentials_factory=lambda _settings: pytest.fail("ADC must not be loaded"),
        environ={},
    )

    with pytest.raises(ServiceUnavailableError):
        provider.get_client()

    assert factory_calls == 0


def test_firestore_uses_adc_factory_only_for_non_emulator_configuration() -> None:
    client = _FakeClosableClient()
    received: dict[str, object] = {}

    def client_factory(**options: object) -> _FakeClosableClient:
        received.update(options)
        return client

    provider = FirestoreClientProvider(
        _settings(),
        client_factory=client_factory,
        credentials_factory=lambda _settings: "synthetic-adc-credential",
        environ={},
    )

    assert provider.get_client() is client
    assert received["credentials"] == "synthetic-adc-credential"
    assert received["project"] == SYNTHETIC_PROJECT


def test_gemini_api_key_mode_is_lazy_and_uses_configured_key_and_model() -> None:
    client = _FakeClosableClient()
    calls: list[dict[str, object]] = []

    def client_factory(**options: object) -> _FakeClosableClient:
        calls.append(options)
        return client

    provider = GeminiProvider(
        _settings(
            gemini_api_key="synthetic-gemini-api-key",
            gemini_model="gemini-test-model",
        ),
        client_factory=client_factory,
    )
    assert calls == []
    assert provider.model == "gemini-test-model"

    assert provider.get_client() is client
    assert provider.get_client() is client
    provider.close()

    assert len(calls) == 1
    assert calls[0] == {"vertexai": False, "api_key": "synthetic-gemini-api-key"}
    assert client.close_count == 1


def test_gemini_vertex_mode_uses_adc_project_and_location() -> None:
    client = _FakeClosableClient()
    calls: list[dict[str, object]] = []
    adc_credential = object()

    def client_factory(**options: object) -> _FakeClosableClient:
        calls.append(options)
        return client

    provider = GeminiProvider(
        _settings(
            gemini_auth_mode="vertex_ai",
            gemini_model="gemini-test-model",
            google_cloud_location="asia-southeast1",
        ),
        client_factory=client_factory,
        credentials_factory=lambda _settings: adc_credential,
    )

    assert provider.get_client() is client
    assert calls == [
        {
            "vertexai": True,
            "project": SYNTHETIC_PROJECT,
            "location": "asia-southeast1",
            "credentials": adc_credential,
        }
    ]


def test_gemini_testing_mode_never_constructs_live_client() -> None:
    factory_calls = 0

    def client_factory(**_options: object) -> _FakeClosableClient:
        nonlocal factory_calls
        factory_calls += 1
        return _FakeClosableClient()

    provider = GeminiProvider(
        _settings(
            app_env="testing",
            gemini_api_key="synthetic-gemini-api-key",
            gemini_model="gemini-test-model",
        ),
        client_factory=client_factory,
    )

    with pytest.raises(ServiceUnavailableError):
        provider.get_client()

    assert factory_calls == 0


def test_gemini_missing_model_or_authentication_fails_safely() -> None:
    provider_without_model = GeminiProvider(
        _settings(gemini_api_key="synthetic-key"),
        client_factory=lambda **_options: _FakeClosableClient(),
    )
    provider_without_key = GeminiProvider(
        _settings(gemini_model="gemini-test-model"),
        client_factory=lambda **_options: _FakeClosableClient(),
    )

    with pytest.raises(ServiceUnavailableError):
        provider_without_model.get_client()
    with pytest.raises(ServiceUnavailableError):
        provider_without_key.get_client()


def test_gemini_sdk_exception_is_mapped_to_safe_api_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = _settings(
        gemini_api_key="synthetic-gemini-api-key",
        gemini_model="gemini-test-model",
    )
    stream = StringIO()
    logger = configure_logging(
        settings,
        stream=stream,
        logger_name=f"govsavi.tests.cloud.{uuid4()}",
    )
    monkeypatch.setattr(
        "app.main.configure_logging",
        lambda _settings, **_kwargs: logger,
    )
    application = create_app()

    def failing_factory(**_options: object) -> _FakeClosableClient:
        raise RuntimeError(SENSITIVE_SDK_MESSAGE)

    provider = GeminiProvider(settings, client_factory=failing_factory)

    @application.get("/__test/gemini-failure")
    def request_gemini(
        gemini: Annotated[GeminiProvider, Depends(get_gemini_provider)],
    ) -> dict[str, bool]:
        gemini.get_client()
        return {"ok": True}

    application.dependency_overrides[get_gemini_provider] = lambda: provider
    response = TestClient(application).get("/__test/gemini-failure")

    assert response.status_code == 503
    assert response.json()["error"]["message"] == "The service is temporarily unavailable."
    assert SENSITIVE_SDK_MESSAGE not in response.text
    assert SENSITIVE_SDK_MESSAGE not in stream.getvalue()


def test_cloud_provider_dependencies_can_be_overridden() -> None:
    application = create_app()
    firebase_provider = FirebaseAppProvider(
        _settings(),
        sdk=_FakeFirebaseAdmin(),
        credential_factory=lambda: "synthetic-credential",
    )
    firestore_provider = FirestoreClientProvider(
        _settings(),
        client_factory=lambda **_options: _FakeClosableClient(),
        credentials_factory=lambda _settings: object(),
    )
    gemini_provider = GeminiProvider(
        _settings(gemini_api_key="synthetic-key", gemini_model="gemini-test-model"),
        client_factory=lambda **_options: _FakeClosableClient(),
    )

    @application.get("/__test/cloud-dependencies")
    def cloud_dependencies(
        firebase: Annotated[FirebaseAppProvider, Depends(get_firebase_provider)],
        firestore: Annotated[FirestoreClientProvider, Depends(get_firestore_provider)],
        gemini: Annotated[GeminiProvider, Depends(get_gemini_provider)],
    ) -> dict[str, bool]:
        return {
            "firebase": firebase is firebase_provider,
            "firestore": firestore is firestore_provider,
            "gemini": gemini is gemini_provider,
        }

    application.dependency_overrides[get_firebase_provider] = lambda: firebase_provider
    application.dependency_overrides[get_firestore_provider] = lambda: firestore_provider
    application.dependency_overrides[get_gemini_provider] = lambda: gemini_provider

    response = TestClient(application).get("/__test/cloud-dependencies")

    assert response.status_code == 200
    assert response.json() == {"firebase": True, "firestore": True, "gemini": True}


def test_app_scoped_clients_close_on_application_shutdown() -> None:
    firestore_client = _FakeClosableClient()
    gemini_client = _FakeClosableClient()
    settings = _settings(gemini_api_key="synthetic-key", gemini_model="gemini-test-model")
    application = create_app()
    application.state.firestore_provider = FirestoreClientProvider(
        settings,
        client_factory=lambda **_options: firestore_client,
        credentials_factory=lambda _settings: object(),
        environ={},
    )
    application.state.gemini_provider = GeminiProvider(
        settings,
        client_factory=lambda **_options: gemini_client,
    )

    @application.get("/__test/cloud-client-lifecycle")
    def cloud_client_lifecycle(
        firestore: Annotated[FirestoreClientProvider, Depends(get_firestore_provider)],
        gemini: Annotated[GeminiProvider, Depends(get_gemini_provider)],
    ) -> dict[str, bool]:
        return {
            "firestore": firestore.get_client() is firestore_client,
            "gemini": gemini.get_client() is gemini_client,
        }

    with TestClient(application) as client:
        response = client.get("/__test/cloud-client-lifecycle")

    assert response.status_code == 200
    assert response.json() == {"firestore": True, "gemini": True}
    assert firestore_client.close_count == 1
    assert gemini_client.close_count == 1
