"""Tests for centralized backend runtime configuration."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError

from app.core.config import Settings, get_settings
from app.core.config.settings import Settings as SettingsFromModule
from app.main import create_app

SETTING_ENV_NAMES = (
    "APP_NAME",
    "APP_ENV",
    "APP_DEBUG",
    "APP_HOST",
    "APP_PORT",
    "API_V1_PREFIX",
    "LOG_LEVEL",
    "FIREBASE_PROJECT_ID",
    "GOOGLE_CLOUD_PROJECT",
    "GOOGLE_CLOUD_LOCATION",
    "GOOGLE_APPLICATION_CREDENTIALS",
    "FIRESTORE_DATABASE_ID",
    "FIREBASE_AUTH_EMULATOR_HOST",
    "FIRESTORE_EMULATOR_HOST",
    "CATALOG_STORAGE_BACKEND",
    "GEMINI_API_KEY",
    "GEMINI_MODEL",
    "GEMINI_AUTH_MODE",
    "AI_RATE_LIMIT_BACKEND",
    "API_RATE_LIMIT_BACKEND",
    "VOICE_INPUT_ENABLED",
    "VOICE_RATE_LIMIT_BACKEND",
    "ALLOWED_ORIGINS",
    "TRUSTED_HOSTS",
    "MAX_UPLOAD_SIZE_MB",
    "DEMO_MODE",
    "ALLOW_REAL_GOVERNMENT_SUBMISSIONS",
    "ALLOW_REAL_IDENTITY_VERIFICATION",
)


def _set_valid_production_environment(
    monkeypatch: pytest.MonkeyPatch,
    **overrides: str,
) -> None:
    environment = {
        "APP_ENV": "production",
        "APP_DEBUG": "false",
        "FIREBASE_PROJECT_ID": "synthetic-govsavi-project",
        "GOOGLE_CLOUD_PROJECT": "synthetic-govsavi-project",
        "GOOGLE_CLOUD_LOCATION": "us-central1",
        "CATALOG_STORAGE_BACKEND": "firestore",
        "ALLOWED_ORIGINS": "https://govsavi.example",
        "TRUSTED_HOSTS": "govsavi.example",
        "GEMINI_AUTH_MODE": "vertex_ai",
        "AI_RATE_LIMIT_BACKEND": "firestore",
        "API_RATE_LIMIT_BACKEND": "firestore",
        "DEMO_MODE": "false",
    }
    environment.update(overrides)
    for name, value in environment.items():
        monkeypatch.setenv(name, value)


@pytest.fixture(autouse=True)
def reset_settings_cache(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    """Keep settings tests isolated from local .env files and each other."""
    monkeypatch.chdir(tmp_path)
    for name in SETTING_ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_settings_have_safe_defaults_without_cloud_credentials() -> None:
    settings = Settings(_env_file=None)

    assert settings.app_name == "GovSavi"
    assert settings.app_title == "GovSavi API"
    assert settings.app_env == "development"
    assert settings.app_debug is False
    assert settings.app_host == "127.0.0.1"
    assert settings.app_port == 8000
    assert settings.api_v1_prefix == "/api/v1"
    assert settings.firebase_project_id is None
    assert settings.google_cloud_project is None
    assert settings.google_cloud_location is None
    assert settings.google_application_credentials is None
    assert settings.gemini_api_key is None
    assert settings.firebase_auth_emulator_host is None
    assert settings.firestore_emulator_host is None
    assert settings.catalog_storage_backend == "memory"
    assert settings.allowed_origins == []
    assert settings.trusted_hosts == []
    assert settings.max_upload_size_mb == 10
    assert settings.demo_mode is True
    assert settings.allow_real_government_submissions is False
    assert settings.allow_real_identity_verification is False


def test_testing_environment_starts_without_cloud_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_ENV", "testing")

    settings = get_settings()

    assert settings.app_env == "testing"
    assert settings.google_application_credentials is None
    assert settings.gemini_api_key is None


def test_legacy_test_environment_name_remains_compatible(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_ENV", "test")

    assert get_settings().app_env == "testing"


def test_get_settings_applies_environment_overrides_and_caches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_NAME", "GovSavi Test")
    monkeypatch.setenv("APP_PORT", "8123")
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://app.example, https://admin.example")
    monkeypatch.setenv("TRUSTED_HOSTS", "localhost, 127.0.0.1")
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-test-key")

    settings = get_settings()

    assert settings.app_name == "GovSavi Test"
    assert settings.app_title == "GovSavi Test API"
    assert settings.app_port == 8123
    assert settings.allowed_origins == ["https://app.example", "https://admin.example"]
    assert settings.trusted_hosts == ["localhost", "127.0.0.1"]
    assert settings.gemini_api_key == SecretStr("synthetic-test-key")
    assert str(settings.gemini_api_key) == "**********"
    assert get_settings() is settings


def test_application_factory_uses_configured_metadata_and_api_prefix(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_NAME", "GovSavi Test")
    monkeypatch.setenv("API_V1_PREFIX", "/custom/v1")

    application = create_app()

    assert application.title == "GovSavi Test API"
    with TestClient(application) as client:
        response = client.get("/custom/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "GovSavi Test",
        "version": "0.1.0",
    }


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("APP_ENV", "preview"),
        ("APP_PORT", "0"),
        ("APP_PORT", "70000"),
        ("APP_PORT", "not-a-port"),
        ("MAX_UPLOAD_SIZE_MB", "0"),
        ("MAX_UPLOAD_SIZE_MB", "101"),
        ("API_V1_PREFIX", "api/v1"),
        ("API_V1_PREFIX", "/api/v1/"),
        ("API_V1_PREFIX", "/api/../v1"),
        ("LOG_LEVEL", "TRACE"),
        ("ALLOWED_ORIGINS", "ftp://govsavi.example"),
        ("ALLOWED_ORIGINS", "https://govsavi.example/path"),
        ("TRUSTED_HOSTS", "https://govsavi.example"),
        ("TRUSTED_HOSTS", "bad host"),
        ("FIREBASE_AUTH_EMULATOR_HOST", "http://127.0.0.1:9099"),
        ("FIRESTORE_EMULATOR_HOST", "127.0.0.1:0"),
        ("CATALOG_STORAGE_BACKEND", "sqlite"),
    ],
)
def test_invalid_configuration_values_raise_validation_error(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    value: str,
) -> None:
    monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError):
        get_settings()


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_staging_and_production_reject_debug_mode(
    monkeypatch: pytest.MonkeyPatch,
    environment: str,
) -> None:
    _set_valid_production_environment(
        monkeypatch,
        APP_ENV=environment,
        APP_DEBUG="true",
    )

    with pytest.raises(ValidationError, match="APP_DEBUG must be false"):
        get_settings()


@pytest.mark.parametrize(
    "name",
    ["FIREBASE_AUTH_EMULATOR_HOST", "FIRESTORE_EMULATOR_HOST"],
)
def test_production_rejects_emulator_endpoints(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
) -> None:
    _set_valid_production_environment(monkeypatch, **{name: "127.0.0.1:8080"})

    with pytest.raises(ValidationError, match="emulators are not allowed"):
        get_settings()


def test_production_rejects_unrestricted_cors(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_valid_production_environment(monkeypatch, ALLOWED_ORIGINS="*")

    with pytest.raises(ValidationError, match="unrestricted origins"):
        get_settings()


def test_production_requires_firestore_catalogue_backend(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_valid_production_environment(monkeypatch, CATALOG_STORAGE_BACKEND="memory")

    with pytest.raises(ValidationError, match="CATALOG_STORAGE_BACKEND must be firestore"):
        get_settings()


def test_production_rejects_unrestricted_trusted_hosts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_valid_production_environment(monkeypatch, TRUSTED_HOSTS="*")

    with pytest.raises(ValidationError, match="explicit hostnames"):
        get_settings()


def test_production_rejects_missing_mandatory_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CATALOG_STORAGE_BACKEND", "firestore")

    with pytest.raises(ValidationError) as error:
        get_settings()

    message = str(error.value)
    assert "FIREBASE_PROJECT_ID" in message
    assert "GOOGLE_CLOUD_PROJECT" in message
    assert "ALLOWED_ORIGINS" in message
    assert "TRUSTED_HOSTS" in message


def test_synthetic_production_configuration_supports_adc_without_service_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_valid_production_environment(monkeypatch)

    settings = Settings(_env_file=None)

    assert settings.app_env == "production"
    assert settings.google_application_credentials is None
    assert settings.gemini_api_key is None
    assert settings.gemini_auth_mode == "vertex_ai"
    assert settings.google_cloud_location == "us-central1"


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_staging_and_production_require_shared_assistant_quota(
    monkeypatch: pytest.MonkeyPatch,
    environment: str,
) -> None:
    _set_valid_production_environment(
        monkeypatch,
        APP_ENV=environment,
        AI_RATE_LIMIT_BACKEND="memory",
    )

    with pytest.raises(ValidationError, match="Assistant API requires shared rate limiting"):
        get_settings()


def test_production_requires_api_key_when_vertex_ai_is_not_selected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_valid_production_environment(monkeypatch, GEMINI_AUTH_MODE="api_key")

    with pytest.raises(ValidationError, match="requires GEMINI_API_KEY"):
        get_settings()


def test_project_ids_must_match_when_both_are_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_valid_production_environment(
        monkeypatch,
        GOOGLE_CLOUD_PROJECT="different-synthetic-project",
    )

    with pytest.raises(ValidationError, match="must identify the same project"):
        get_settings()


@pytest.mark.parametrize(
    "name",
    [
        "ALLOW_REAL_GOVERNMENT_SUBMISSIONS",
        "ALLOW_REAL_IDENTITY_VERIFICATION",
    ],
)
def test_unauthorized_real_integration_flags_are_rejected(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
) -> None:
    monkeypatch.setenv(name, "true")

    with pytest.raises(ValidationError, match="not authorized"):
        get_settings()


@pytest.mark.parametrize(
    ("name", "secret"),
    [
        ("GEMINI_API_KEY", "synthetic-gemini-secret"),
        ("GOOGLE_APPLICATION_CREDENTIALS", "/synthetic/private/key.json"),
    ],
)
def test_validation_errors_do_not_expose_secret_values(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    secret: str,
) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv(name, secret)

    with pytest.raises(ValidationError) as error:
        get_settings()

    assert secret not in str(error.value)
    assert secret not in repr(error.value.errors())
    assert error.value.__context__ is None


def test_configuration_package_preserves_public_imports() -> None:
    assert Settings is SettingsFromModule
    assert get_settings.__module__ == "app.core.config.settings"
