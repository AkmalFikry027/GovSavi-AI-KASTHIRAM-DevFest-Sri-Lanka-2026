"""Integration checks for the Step 10 backend runtime foundation."""

import asyncio
import json
import sys
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from io import StringIO
from typing import Annotated
from uuid import UUID, uuid4

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError

from app.core.config import Settings, get_settings
from app.core.exceptions import APIErrorResponse, ErrorCode, ServiceUnavailableError
from app.core.logging import configure_logging, current_request_id
from app.core.security import Operation, SafetyPolicy, get_safety_policy
from app.db import FirestoreClientProvider, get_firestore_provider
from app.integrations._configuration import validate_emulator_endpoint
from app.integrations.firebase import FirebaseAppProvider, get_firebase_provider
from app.integrations.firebase.provider import FirebaseApp
from app.integrations.gemini import GeminiProvider, get_gemini_provider
from app.main import create_app

SYNTHETIC_MARKER = "synthetic-sensitive-integration-marker"
SYNTHETIC_PROJECT = "demo-govsavi-runtime"


def _settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "_env_file": None,
        "app_env": "development",
        "firebase_project_id": SYNTHETIC_PROJECT,
        "google_cloud_project": SYNTHETIC_PROJECT,
    }
    values.update(overrides)
    return Settings(**values)


def _application_with_log_stream(
    monkeypatch: pytest.MonkeyPatch,
    settings: Settings,
    stream: StringIO,
):
    logger = configure_logging(
        settings,
        stream=stream,
        logger_name=f"govsavi.integration.{uuid4()}",
    )
    monkeypatch.setattr(
        "app.main.configure_logging",
        lambda _settings, **_kwargs: logger,
    )
    return create_app(settings)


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
        project_id = options.get("projectId")
        if not isinstance(project_id, str):
            raise ValueError("project ID missing")
        app = _FakeFirebaseApp(project_id)
        self.apps[name] = app
        self.initialized.append((credential, options, name))
        return app


class _FakeClosableClient:
    def __init__(self) -> None:
        self.close_count = 0

    def close(self) -> None:
        self.close_count += 1


def test_startup_shutdown_and_health_need_no_cloud_credentials() -> None:
    settings = Settings(_env_file=None)
    application = create_app(settings)

    with TestClient(application) as client:
        response = client.get("/api/v1/health")
        assert application.state.firestore_provider._client is None
        assert application.state.gemini_provider._client is None

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "GovSavi",
        "version": "0.1.0",
    }
    assert application.state.firestore_provider._client is None
    assert application.state.gemini_provider._client is None


def test_openapi_lists_health_step_eleven_and_catalogue_routes() -> None:
    application = create_app(Settings(_env_file=None))

    with TestClient(application) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert set(paths) == {
        "/api/v1/health",
        "/api/v1/accounts/me",
        "/api/v1/accounts/me/profile",
        "/api/v1/accounts/me/deletion-requests",
        "/api/v1/auth/sessions/revoke",
        "/api/v1/accounts/me/identity-assurance",
        "/api/v1/accounts/me/identity-assurance/simulations",
        "/api/v1/services",
        "/api/v1/services/search",
        "/api/v1/services/{service_id}",
        "/api/v1/departments",
        "/api/v1/departments/{department_id}",
        "/api/v1/journeys/preview",
        "/api/v1/journeys",
        "/api/v1/journeys/{journey_id}",
        "/api/v1/journeys/{journey_id}/progress",
        "/api/v1/forms/templates",
        "/api/v1/forms/templates/{template_id}/{version}",
        "/api/v1/forms/templates/{template_id}/{version}/validate",
        "/api/v1/applications/drafts",
        "/api/v1/applications/drafts/{draft_id}",
        "/api/v1/applications/drafts/{draft_id}/sync",
        "/api/v1/applications/drafts/{draft_id}/documents",
        "/api/v1/applications/drafts/{draft_id}/documents/{document_id}",
        "/api/v1/applications/drafts/{draft_id}/documents/{document_id}/synthetic-sample",
        "/api/v1/applications/drafts/{draft_id}/documents/{document_id}/corrections",
        "/api/v1/applications/drafts/{draft_id}/review",
        "/api/v1/applications/drafts/{draft_id}/review/confirm",
        "/api/v1/applications/drafts/{draft_id}/simulated-submission",
        "/api/v1/applications/submissions",
        "/api/v1/applications/submissions/{draft_id}",
        "/api/v1/applications/submissions/{draft_id}/cancel",
        "/api/v1/wallet",
        "/api/v1/wallet/documents/{draft_id}/{document_id}/{reference_id}",
        "/api/v1/notifications",
        "/api/v1/notifications/preferences",
        "/api/v1/notifications/{notification_id}/read",
        "/api/v1/life-navigator/events",
        "/api/v1/life-navigator/events/{event_id}",
        "/api/v1/life-navigator/detect",
        "/api/v1/assistant/answers",
        "/api/v1/voice/transcriptions",
    }
    assert set(paths["/api/v1/accounts/me"]) == {"get", "post"}
    assert set(paths["/api/v1/accounts/me/profile"]) == {"patch"}
    assert set(paths["/api/v1/accounts/me/deletion-requests"]) == {"post"}
    assert set(paths["/api/v1/auth/sessions/revoke"]) == {"post"}
    assert set(paths["/api/v1/accounts/me/identity-assurance"]) == {"get"}
    assert set(paths["/api/v1/accounts/me/identity-assurance/simulations"]) == {"post"}
    assert set(paths["/api/v1/services"]) == {"get"}
    assert set(paths["/api/v1/services/search"]) == {"get"}
    assert set(paths["/api/v1/services/{service_id}"]) == {"get"}
    assert set(paths["/api/v1/departments"]) == {"get"}
    assert set(paths["/api/v1/departments/{department_id}"]) == {"get"}
    assert set(paths["/api/v1/journeys/preview"]) == {"post"}
    assert set(paths["/api/v1/journeys"]) == {"get", "post"}
    assert set(paths["/api/v1/journeys/{journey_id}"]) == {"get"}
    assert set(paths["/api/v1/journeys/{journey_id}/progress"]) == {"patch"}
    assert set(paths["/api/v1/forms/templates"]) == {"get"}
    assert set(paths["/api/v1/forms/templates/{template_id}/{version}"]) == {"get"}
    assert set(paths["/api/v1/forms/templates/{template_id}/{version}/validate"]) == {"post"}
    assert set(paths["/api/v1/applications/drafts"]) == {"get", "post"}
    assert set(paths["/api/v1/applications/drafts/{draft_id}"]) == {"get", "patch", "delete"}
    assert set(paths["/api/v1/applications/drafts/{draft_id}/documents"]) == {"get"}
    assert set(paths["/api/v1/applications/drafts/{draft_id}/documents/{document_id}"]) == {"patch"}
    assert set(
        paths["/api/v1/applications/drafts/{draft_id}/documents/{document_id}/synthetic-sample"]
    ) == {"post"}
    assert set(
        paths["/api/v1/applications/drafts/{draft_id}/documents/{document_id}/corrections"]
    ) == {"patch"}
    assert set(paths["/api/v1/applications/drafts/{draft_id}/review"]) == {"get"}
    assert set(paths["/api/v1/applications/drafts/{draft_id}/review/confirm"]) == {"post"}
    assert set(paths["/api/v1/life-navigator/events"]) == {"get"}
    assert set(paths["/api/v1/life-navigator/events/{event_id}"]) == {"get"}
    assert set(paths["/api/v1/life-navigator/detect"]) == {"post"}
    assert set(paths["/api/v1/assistant/answers"]) == {"post"}
    assert set(paths["/api/v1/voice/transcriptions"]) == {"post"}


def test_mounted_health_route_logs_its_full_safe_template(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream = StringIO()
    application = _application_with_log_stream(monkeypatch, _settings(), stream)

    with TestClient(application) as client:
        response = client.get("/api/v1/health")

    entry = json.loads(stream.getvalue())
    assert response.status_code == 200
    assert entry["route_template"] == "/api/v1/health"


def test_safety_and_internal_errors_keep_correlation_without_sensitive_data(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream = StringIO()
    application = _application_with_log_stream(
        monkeypatch,
        _settings(app_debug=True),
        stream,
    )
    assert application.debug is True

    @application.get("/__test/denied/{citizen_id}")
    def denied(
        citizen_id: str,
        policy: Annotated[SafetyPolicy, Depends(get_safety_policy)],
    ) -> None:
        _ = citizen_id
        policy.enforce(Operation.REAL_GOVERNMENT_PAYMENT)

    @application.get("/__test/failure/{citizen_id}")
    def failure(citizen_id: str) -> None:
        raise RuntimeError(f"internal marker: {citizen_id}")

    with TestClient(application, raise_server_exceptions=False) as client:
        denied_response = client.get(f"/__test/denied/{SYNTHETIC_MARKER}")
        failure_response = client.get(
            f"/__test/failure/{SYNTHETIC_MARKER}?token={SYNTHETIC_MARKER}"
        )

    denied_payload = APIErrorResponse.model_validate(denied_response.json())
    failure_payload = APIErrorResponse.model_validate(failure_response.json())
    assert denied_response.status_code == 403
    assert denied_payload.error.code is ErrorCode.SAFETY_POLICY_DENIED
    assert denied_response.headers["x-request-id"] == denied_payload.request_id
    assert failure_response.status_code == 500
    assert failure_payload.error.code is ErrorCode.INTERNAL_ERROR
    assert failure_response.headers["x-request-id"] == failure_payload.request_id
    assert SYNTHETIC_MARKER not in denied_response.text
    assert SYNTHETIC_MARKER not in failure_response.text

    records = [json.loads(line) for line in stream.getvalue().splitlines()]
    assert [entry["route_template"] for entry in records] == [
        "/__test/denied/{citizen_id}",
        "/__test/failure/{citizen_id}",
    ]
    assert [entry["status_code"] for entry in records] == [403, 500]
    assert SYNTHETIC_MARKER not in stream.getvalue()
    assert "Traceback" not in stream.getvalue()


class _ValidationPayload(BaseModel):
    password: str
    count: int


def test_validation_and_configuration_failures_redact_sensitive_markers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream = StringIO()
    application = _application_with_log_stream(monkeypatch, _settings(), stream)

    @application.post("/__test/validation")
    def validation(payload: _ValidationPayload) -> dict[str, int]:
        return {"count": payload.count}

    with TestClient(application) as client:
        response = client.post(
            "/__test/validation",
            json={"password": SYNTHETIC_MARKER, "count": SYNTHETIC_MARKER},
        )

    assert response.status_code == 422
    assert SYNTHETIC_MARKER not in response.text
    assert SYNTHETIC_MARKER not in stream.getvalue()

    with pytest.raises(ValidationError) as error:
        Settings(
            _env_file=None,
            app_env="production",
            catalog_storage_backend="firestore",
            gemini_api_key=SYNTHETIC_MARKER,
        )

    assert SYNTHETIC_MARKER not in str(error.value)
    assert SYNTHETIC_MARKER not in repr(error.value.errors())


def test_cloud_provider_overrides_are_lazy_and_close_clients_on_shutdown() -> None:
    settings = _settings(
        firebase_auth_emulator_host="127.0.0.1:9099",
        firestore_emulator_host="127.0.0.1:8080",
        firestore_database_id="synthetic-runtime-db",
        gemini_api_key="synthetic-runtime-key",
        gemini_model="gemini-runtime-test-model",
    )
    application = create_app(settings)
    firebase_sdk = _FakeFirebaseAdmin()
    firestore_client = _FakeClosableClient()
    gemini_client = _FakeClosableClient()
    firebase_provider = FirebaseAppProvider(
        settings,
        sdk=firebase_sdk,
        credential_factory=lambda: "synthetic-emulator-credential",
        environ={"FIREBASE_AUTH_EMULATOR_HOST": "127.0.0.1:9099"},
    )
    firestore_provider = FirestoreClientProvider(
        settings,
        client_factory=lambda **_options: firestore_client,
        environ={"FIRESTORE_EMULATOR_HOST": "127.0.0.1:8080"},
    )
    gemini_provider = GeminiProvider(
        settings,
        client_factory=lambda **_options: gemini_client,
    )
    application.state.firebase_provider = firebase_provider
    application.state.firestore_provider = firestore_provider
    application.state.gemini_provider = gemini_provider
    application.dependency_overrides[get_firebase_provider] = lambda: firebase_provider
    application.dependency_overrides[get_firestore_provider] = lambda: firestore_provider
    application.dependency_overrides[get_gemini_provider] = lambda: gemini_provider

    @application.get("/__test/cloud-providers")
    def cloud_providers(
        firebase: Annotated[FirebaseAppProvider, Depends(get_firebase_provider)],
        firestore: Annotated[FirestoreClientProvider, Depends(get_firestore_provider)],
        gemini: Annotated[GeminiProvider, Depends(get_gemini_provider)],
    ) -> dict[str, bool]:
        firebase_app = firebase.get_app()
        return {
            "firebase": firebase_app.project_id == SYNTHETIC_PROJECT,
            "firestore": firestore.get_client() is firestore_client,
            "gemini": gemini.get_client() is gemini_client,
        }

    assert firebase_sdk.initialized == []
    assert firestore_client.close_count == 0
    assert gemini_client.close_count == 0

    with TestClient(application) as client:
        response = client.get("/__test/cloud-providers")

    assert response.status_code == 200
    assert response.json() == {"firebase": True, "firestore": True, "gemini": True}
    assert len(firebase_sdk.initialized) == 1
    assert firestore_client.close_count == 1
    assert gemini_client.close_count == 1


def test_firebase_initialization_errors_are_safe_and_do_not_log_sdk_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FailingFirebaseAdmin(_FakeFirebaseAdmin):
        def initialize_app(
            self,
            credential: object,
            options: Mapping[str, object],
            name: str,
        ) -> FirebaseApp:
            raise RuntimeError(SYNTHETIC_MARKER)

    stream = StringIO()
    settings = _settings()
    application = _application_with_log_stream(monkeypatch, settings, stream)
    provider = FirebaseAppProvider(
        settings,
        sdk=_FailingFirebaseAdmin(),
        credential_factory=lambda: "synthetic-credential",
        environ={},
    )
    application.dependency_overrides[get_firebase_provider] = lambda: provider

    @application.get("/__test/firebase-error")
    def firebase_error(
        firebase: Annotated[FirebaseAppProvider, Depends(get_firebase_provider)],
    ) -> None:
        firebase.get_app()

    with TestClient(application, raise_server_exceptions=False) as client:
        response = client.get("/__test/firebase-error")

    assert response.status_code == 503
    assert SYNTHETIC_MARKER not in response.text
    assert SYNTHETIC_MARKER not in stream.getvalue()


def test_emulator_environment_mismatch_fails_closed_without_mutation() -> None:
    settings = _settings(firestore_emulator_host="127.0.0.1:8080")
    environment = {"FIRESTORE_EMULATOR_HOST": "127.0.0.1:8080"}
    snapshot = environment.copy()

    assert (
        validate_emulator_endpoint(
            settings,
            variable="FIRESTORE_EMULATOR_HOST",
            configured_host=settings.firestore_emulator_host,
            environ=environment,
        )
        == "127.0.0.1:8080"
    )
    assert environment == snapshot

    conflicting_settings = _settings(firestore_emulator_host="127.0.0.1:8181")
    with pytest.raises(ServiceUnavailableError):
        validate_emulator_endpoint(
            conflicting_settings,
            variable="FIRESTORE_EMULATOR_HOST",
            configured_host=conflicting_settings.firestore_emulator_host,
            environ=environment,
        )
    assert environment == snapshot


def test_firestore_emulator_mismatch_never_constructs_a_client() -> None:
    factory_calls = 0

    def client_factory(**_options: object) -> _FakeClosableClient:
        nonlocal factory_calls
        factory_calls += 1
        return _FakeClosableClient()

    settings = _settings(firestore_emulator_host="127.0.0.1:8181")
    provider = FirestoreClientProvider(
        settings,
        client_factory=client_factory,
        environ={"FIRESTORE_EMULATOR_HOST": "127.0.0.1:8080"},
    )

    with pytest.raises(ServiceUnavailableError):
        provider.get_client()

    assert factory_calls == 0


def test_emulator_client_failure_does_not_retry_with_adc_or_live_service() -> None:
    factory_calls = 0

    def failing_emulator_factory(**_options: object) -> _FakeClosableClient:
        nonlocal factory_calls
        factory_calls += 1
        raise RuntimeError(SYNTHETIC_MARKER)

    settings = _settings(
        app_env="testing",
        firestore_emulator_host="127.0.0.1:8080",
    )
    provider = FirestoreClientProvider(
        settings,
        client_factory=failing_emulator_factory,
        credentials_factory=lambda _settings: pytest.fail("Emulator must not request ADC"),
        environ={"FIRESTORE_EMULATOR_HOST": "127.0.0.1:8080"},
    )

    with pytest.raises(ServiceUnavailableError) as error:
        provider.get_client()

    assert factory_calls == 1
    assert SYNTHETIC_MARKER not in str(error.value)


def test_existing_firebase_app_with_incompatible_project_is_rejected() -> None:
    sdk = _FakeFirebaseAdmin()
    sdk.apps["fixed-test-name"] = _FakeFirebaseApp("different-synthetic-project")
    provider = FirebaseAppProvider(
        _settings(),
        sdk=sdk,
        credential_factory=lambda: "synthetic-credential",
        app_name="fixed-test-name",
        environ={},
    )

    with pytest.raises(ServiceUnavailableError):
        provider.get_app()

    assert sdk.initialized == []


def test_testing_providers_require_local_emulators_and_block_live_gemini(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = _settings(
        app_env="testing",
        firebase_auth_emulator_host="127.0.0.1:9099",
        firestore_emulator_host="127.0.0.1:8080",
        firestore_database_id="synthetic-runtime-db",
        gemini_api_key="synthetic-runtime-key",
        gemini_model="gemini-runtime-test-model",
    )
    fake_sdk = _FakeFirebaseAdmin()
    monkeypatch.setitem(sys.modules, "firebase_admin", fake_sdk)
    firebase_provider = FirebaseAppProvider(
        settings,
        environ={"FIREBASE_AUTH_EMULATOR_HOST": "127.0.0.1:9099"},
    )
    firebase_app = firebase_provider.get_app()
    firebase_credential = fake_sdk.initialized[0][0]
    assert firebase_app.project_id == SYNTHETIC_PROJECT
    assert firebase_credential.__class__.__name__ == "AnonymousCredentials"

    firestore_calls: list[dict[str, object]] = []
    emulator_firestore_client = _FakeClosableClient()
    firestore_provider = FirestoreClientProvider(
        settings,
        client_factory=lambda **options: (
            firestore_calls.append(options) or emulator_firestore_client
        ),
        environ={"FIRESTORE_EMULATOR_HOST": "127.0.0.1:8080"},
        credentials_factory=lambda _settings: pytest.fail("ADC must not be used for emulator"),
    )
    assert firestore_provider.get_client() is emulator_firestore_client
    assert firestore_calls[0]["credentials"].__class__.__name__ == "AnonymousCredentials"
    firestore_provider.close()

    gemini_factory_calls = 0

    def gemini_factory(**_options: object) -> _FakeClosableClient:
        nonlocal gemini_factory_calls
        gemini_factory_calls += 1
        return _FakeClosableClient()

    gemini_provider = GeminiProvider(settings, client_factory=gemini_factory)
    with pytest.raises(ServiceUnavailableError):
        gemini_provider.get_client()
    assert gemini_factory_calls == 0


def test_production_settings_reject_unsafe_runtime_configuration() -> None:
    with pytest.raises(ValidationError, match="DEMO_MODE must be false"):
        Settings(
            _env_file=None,
            app_env="production",
            catalog_storage_backend="firestore",
            demo_mode=True,
            ai_rate_limit_backend="firestore",
            firebase_project_id=SYNTHETIC_PROJECT,
            google_cloud_project=SYNTHETIC_PROJECT,
            google_cloud_location="asia-southeast1",
            allowed_origins=["https://govsavi.example"],
            trusted_hosts=["govsavi.example"],
            gemini_auth_mode="vertex_ai",
        )


def test_application_instances_keep_settings_and_loggers_isolated(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("APP_NAME", "Synthetic GovSavi One")
    get_settings.cache_clear()
    first_application = create_app(get_settings())

    monkeypatch.setenv("APP_NAME", "Synthetic GovSavi Two")
    get_settings.cache_clear()
    second_application = create_app(get_settings())
    get_settings.cache_clear()

    assert first_application is not second_application
    assert first_application.state.settings.app_name == "Synthetic GovSavi One"
    assert second_application.state.settings.app_name == "Synthetic GovSavi Two"
    assert first_application.state.logger is not second_application.state.logger
    assert (
        first_application.state.firestore_provider
        is not second_application.state.firestore_provider
    )
    second_application_duplicate = create_app(second_application.state.settings)
    assert second_application_duplicate.state.logger is second_application.state.logger
    assert len(second_application.state.logger.handlers) == 1

    with (
        TestClient(first_application) as first_client,
        TestClient(second_application) as second_client,
    ):
        first_response = first_client.get("/api/v1/health")
        second_response = second_client.get("/api/v1/health")

    assert first_response.json()["service"] == "Synthetic GovSavi One"
    assert second_response.json()["service"] == "Synthetic GovSavi Two"


def test_cloud_client_cleanup_is_independent_between_app_instances() -> None:
    first_settings = _settings(
        app_name="Synthetic First",
        gemini_api_key="synthetic-first-key",
        gemini_model="gemini-first-test-model",
    )
    second_settings = _settings(
        app_name="Synthetic Second",
        gemini_api_key="synthetic-second-key",
        gemini_model="gemini-second-test-model",
    )
    first_application = create_app(first_settings)
    second_application = create_app(second_settings)
    first_firestore_client = _FakeClosableClient()
    second_firestore_client = _FakeClosableClient()
    first_gemini_client = _FakeClosableClient()
    second_gemini_client = _FakeClosableClient()
    first_application.state.firestore_provider = FirestoreClientProvider(
        first_settings,
        client_factory=lambda **_options: first_firestore_client,
        credentials_factory=lambda _settings: "synthetic-first-credential",
        environ={},
    )
    second_application.state.firestore_provider = FirestoreClientProvider(
        second_settings,
        client_factory=lambda **_options: second_firestore_client,
        credentials_factory=lambda _settings: "synthetic-second-credential",
        environ={},
    )
    first_application.state.gemini_provider = GeminiProvider(
        first_settings,
        client_factory=lambda **_options: first_gemini_client,
    )
    second_application.state.gemini_provider = GeminiProvider(
        second_settings,
        client_factory=lambda **_options: second_gemini_client,
    )

    for application, path in (
        (first_application, "/__test/lifecycle-first"),
        (second_application, "/__test/lifecycle-second"),
    ):

        @application.get(path)
        def use_clients(
            firestore: Annotated[FirestoreClientProvider, Depends(get_firestore_provider)],
            gemini: Annotated[GeminiProvider, Depends(get_gemini_provider)],
        ) -> dict[str, bool]:
            return {
                "firestore": firestore.get_client() is not None,
                "gemini": gemini.get_client() is not None,
            }

    with TestClient(first_application) as first_client:
        response = first_client.get("/__test/lifecycle-first")

    assert response.status_code == 200
    assert response.json() == {"firestore": True, "gemini": True}
    assert first_firestore_client.close_count == 1
    assert first_gemini_client.close_count == 1
    assert second_firestore_client.close_count == 0
    assert second_gemini_client.close_count == 0

    with TestClient(second_application) as second_client:
        response = second_client.get("/__test/lifecycle-second")

    assert response.status_code == 200
    assert response.json() == {"firestore": True, "gemini": True}
    assert second_firestore_client.close_count == 1
    assert second_gemini_client.close_count == 1


def test_concurrent_requests_have_unique_correlated_contexts() -> None:
    application = create_app(_settings())

    @application.get("/__test/concurrent-context")
    async def concurrent_context() -> dict[str, str | None]:
        await asyncio.sleep(0.005)
        return {"request_id": current_request_id()}

    def read_ids(client: TestClient) -> tuple[str, str | None]:
        response = client.get("/__test/concurrent-context")
        return response.headers["x-request-id"], response.json()["request_id"]

    with TestClient(application) as client:
        with ThreadPoolExecutor(max_workers=8) as executor:
            responses = list(executor.map(read_ids, [client] * 16))

    header_ids = [header_id for header_id, _ in responses]
    assert len(set(header_ids)) == len(header_ids)
    assert all(header_id == body_id and UUID(header_id) for header_id, body_id in responses)
    assert current_request_id() is None


def test_settings_cache_is_reset_between_distinct_app_configurations(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("APP_NAME", "Synthetic Cache First")
    get_settings.cache_clear()
    first_settings = get_settings()

    monkeypatch.setenv("APP_NAME", "Synthetic Cache Second")
    assert get_settings() is first_settings
    get_settings.cache_clear()
    second_settings = get_settings()
    assert second_settings is not first_settings
    assert second_settings.app_name == "Synthetic Cache Second"
    get_settings.cache_clear()
