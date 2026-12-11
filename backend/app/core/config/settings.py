"""Typed application settings loaded from environment variables or an optional .env file."""

from functools import lru_cache
from ipaddress import ip_address
from re import fullmatch
from typing import Annotated, Any, Literal, Self
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, ValidationError, field_validator, model_validator
from pydantic_core import InitErrorDetails
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from app.metadata import API_V1_PREFIX, APP_DESCRIPTION, APP_VERSION, SERVICE_NAME


class Settings(BaseSettings):
    """Validated runtime configuration for the GovSavi backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        hide_input_in_errors=True,
        str_strip_whitespace=True,
    )

    app_name: str = Field(default=SERVICE_NAME, min_length=1)
    app_description: str = APP_DESCRIPTION
    app_version: str = APP_VERSION
    app_env: Literal["development", "testing", "staging", "production"] = "development"
    app_debug: bool = False
    app_host: str = "127.0.0.1"
    app_port: int = Field(default=8000, ge=1, le=65535)
    api_v1_prefix: str = API_V1_PREFIX
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    firebase_project_id: str | None = Field(default=None, min_length=1)
    google_cloud_project: str | None = Field(default=None, min_length=1)
    google_cloud_location: str | None = Field(default=None, min_length=1)
    google_application_credentials: SecretStr | None = None
    firestore_database_id: str = Field(default="(default)", min_length=1)
    firebase_auth_emulator_host: str | None = None
    firestore_emulator_host: str | None = None
    catalog_storage_backend: Literal["memory", "firestore"] = "memory"
    journey_storage_backend: Literal["memory", "firestore"] = "memory"
    draft_storage_backend: Literal["memory", "firestore"] = "memory"

    gemini_api_key: SecretStr | None = None
    gemini_model: str | None = None
    gemini_auth_mode: Literal["api_key", "vertex_ai"] = "api_key"
    ai_provider_enabled: bool = Field(default=False)
    ai_max_question_length: int = Field(default=2000, ge=1, le=2000)
    ai_max_retrieved_segments: int = Field(default=5, ge=1, le=5)
    ai_max_context_characters: int = Field(default=12000, ge=1, le=12000)
    ai_max_answer_length: int = Field(default=4000, ge=1, le=4000)
    ai_provider_timeout_seconds: int = Field(default=30, ge=1, le=30)
    ai_transient_retry_count: int = Field(default=1, ge=0, le=1)
    ai_rate_limit_backend: Literal["memory", "firestore"] = "memory"
    ai_requests_per_minute: int = Field(default=5, ge=1, le=60)
    ai_global_requests_per_minute: int = Field(default=30, ge=1, le=600)
    ai_daily_request_budget: int = Field(default=500, ge=1, le=10000)

    api_rate_limit_backend: Literal["memory", "firestore"] = "memory"
    api_rate_limit_window_seconds: int = Field(default=60, ge=10, le=3600)
    api_rate_limit_burst_window_seconds: int = Field(default=10, ge=1, le=60)
    api_rate_limit_public_requests: int = Field(default=120, ge=1, le=10000)
    api_rate_limit_public_burst: int = Field(default=30, ge=1, le=1000)
    api_rate_limit_write_requests: int = Field(default=30, ge=1, le=1000)
    api_rate_limit_write_burst: int = Field(default=8, ge=1, le=500)
    api_rate_limit_sensitive_requests: int = Field(default=10, ge=1, le=500)
    api_rate_limit_sensitive_burst: int = Field(default=3, ge=1, le=100)
    api_rate_limit_max_memory_keys: int = Field(default=10000, ge=100, le=100000)

    voice_input_enabled: bool = False
    voice_tts_enabled: bool = False
    voice_rate_limit_backend: Literal["memory", "firestore"] = "memory"
    voice_max_upload_size_mb: int = Field(default=5, ge=1, le=10)
    voice_max_duration_seconds: int = Field(default=30, ge=1, le=60)

    allowed_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)
    trusted_hosts: Annotated[list[str], NoDecode] = Field(default_factory=list)
    max_upload_size_mb: int = Field(default=10, ge=1, le=100)

    demo_mode: bool = True
    allow_real_government_submissions: bool = False
    allow_real_identity_verification: bool = False
    demo_verification_event_retention_days: int | None = Field(default=None, ge=1)
    demo_verification_idempotency_retention_days: int | None = Field(default=None, ge=1)

    def __init__(self, **values: Any) -> None:
        sanitized_error: ValidationError | None = None
        try:
            super().__init__(**values)
        except ValidationError as error:
            safe_errors: list[InitErrorDetails] = []
            for detail in error.errors():
                safe_error: InitErrorDetails = {
                    "type": detail["type"],
                    "loc": detail["loc"],
                    "input": "[redacted]",
                }
                if "ctx" in detail:
                    safe_error["ctx"] = detail["ctx"]
                safe_errors.append(safe_error)
            sanitized_error = ValidationError.from_exception_data(
                type(self).__name__,
                safe_errors,
                hide_input=True,
            )
        if sanitized_error is not None:
            raise sanitized_error

    @field_validator("app_env", mode="before")
    @classmethod
    def normalize_test_environment_name(cls, value: object) -> object:
        return "testing" if value == "test" else value

    @field_validator("allowed_origins", "trusted_hosts", mode="before")
    @classmethod
    def parse_csv_values(cls, value: object) -> object:
        if isinstance(value, str):
            return [entry.strip() for entry in value.split(",") if entry.strip()]
        return value

    @field_validator("api_v1_prefix")
    @classmethod
    def validate_api_v1_prefix(cls, value: str) -> str:
        segments = value[1:].split("/")
        if not fullmatch(r"/[A-Za-z0-9._~-]+(?:/[A-Za-z0-9._~-]+)*", value) or any(
            segment in {".", ".."} for segment in segments
        ):
            raise ValueError("API_V1_PREFIX must be a non-root URL path without query or fragment")
        return value

    @field_validator("allowed_origins")
    @classmethod
    def validate_allowed_origins(cls, origins: list[str]) -> list[str]:
        for origin in origins:
            if origin == "*":
                continue
            try:
                parsed = urlsplit(origin)
                _ = parsed.port
            except ValueError as error:
                raise ValueError("ALLOWED_ORIGINS must contain valid HTTP(S) origins") from error
            if (
                parsed.scheme not in {"http", "https"}
                or parsed.hostname is None
                or parsed.username is not None
                or parsed.password is not None
                or parsed.path
                or parsed.query
                or parsed.fragment
                or "?" in origin
                or "#" in origin
                or not _is_valid_hostname(parsed.hostname)
            ):
                raise ValueError(
                    "ALLOWED_ORIGINS must contain HTTP(S) origins without paths or credentials"
                )
        return origins

    @field_validator("trusted_hosts")
    @classmethod
    def validate_trusted_hosts(cls, hosts: list[str]) -> list[str]:
        for host in hosts:
            if host == "*":
                continue
            wildcard = host.startswith("*.")
            candidate = host[2:] if wildcard else host
            if "*" in candidate:
                raise ValueError("TRUSTED_HOSTS must contain valid hostnames")
            try:
                parsed = urlsplit(f"//{host}")
                _ = parsed.port
            except ValueError as error:
                raise ValueError("TRUSTED_HOSTS must contain valid hostnames") from error
            if (
                parsed.hostname is None
                or parsed.username is not None
                or parsed.password is not None
                or parsed.path
                or parsed.query
                or parsed.fragment
            ):
                raise ValueError("TRUSTED_HOSTS must contain valid hostnames")
            hostname = parsed.hostname[2:] if wildcard else parsed.hostname
            if not _is_valid_hostname(hostname):
                raise ValueError("TRUSTED_HOSTS must contain valid hostnames")
        return hosts

    @field_validator("firebase_auth_emulator_host", "firestore_emulator_host")
    @classmethod
    def validate_emulator_host(cls, host: str | None) -> str | None:
        if host is None:
            return None
        try:
            parsed = urlsplit(f"//{host}")
            port = parsed.port
        except ValueError as error:
            raise ValueError("Emulator endpoints must use host:port format") from error
        if (
            parsed.hostname is None
            or port is None
            or not 1 <= port <= 65535
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path
            or parsed.query
            or parsed.fragment
            or not _is_valid_hostname(parsed.hostname)
        ):
            raise ValueError("Emulator endpoints must use host:port format")
        return host

    @model_validator(mode="after")
    def validate_environment_safety(self) -> Self:
        if self.app_env in {"staging", "production"} and self.app_debug:
            raise ValueError("APP_DEBUG must be false in staging and production")

        if self.voice_tts_enabled:
            raise ValueError("VOICE_TTS_ENABLED requires a consent and playback contract")

        if (
            self.app_env in {"staging", "production"}
            and self.voice_input_enabled
            and self.voice_rate_limit_backend != "firestore"
        ):
            raise ValueError("VOICE_INPUT_ENABLED requires shared rate limiting")

        if (
            self.firebase_project_id
            and self.google_cloud_project
            and self.firebase_project_id != self.google_cloud_project
        ):
            raise ValueError(
                "FIREBASE_PROJECT_ID and GOOGLE_CLOUD_PROJECT must identify the same project"
            )

        if self.allow_real_government_submissions or self.allow_real_identity_verification:
            raise ValueError(
                "Real government submissions and identity verification are not authorized"
            )

        for name, value in (
            (
                "DEMO_VERIFICATION_EVENT_RETENTION_DAYS",
                self.demo_verification_event_retention_days,
            ),
            (
                "DEMO_VERIFICATION_IDEMPOTENCY_RETENTION_DAYS",
                self.demo_verification_idempotency_retention_days,
            ),
        ):
            if value is not None and value != 30:
                raise ValueError(f"{name} must use the owner-approved prototype value of 30")

        if self.app_env not in {"development", "testing"} and any(
            value is not None
            for value in (
                self.demo_verification_event_retention_days,
                self.demo_verification_idempotency_retention_days,
            )
        ):
            raise ValueError("Prototype verification retention settings are not allowed here")

        if self.gemini_auth_mode == "vertex_ai":
            if not self.google_cloud_project:
                raise ValueError("GEMINI_AUTH_MODE=vertex_ai requires GOOGLE_CLOUD_PROJECT")
            if not self.google_cloud_location:
                raise ValueError("GEMINI_AUTH_MODE=vertex_ai requires GOOGLE_CLOUD_LOCATION")

        if self.app_env == "production":
            if self.catalog_storage_backend != "firestore":
                raise ValueError("Production CATALOG_STORAGE_BACKEND must be firestore")

            missing = [
                name
                for name, value in (
                    ("FIREBASE_PROJECT_ID", self.firebase_project_id),
                    ("GOOGLE_CLOUD_PROJECT", self.google_cloud_project),
                    ("ALLOWED_ORIGINS", self.allowed_origins),
                    ("TRUSTED_HOSTS", self.trusted_hosts),
                )
                if not value
            ]
            if missing:
                raise ValueError(
                    f"Production configuration is missing required values: {', '.join(missing)}"
                )

            if self.firebase_auth_emulator_host or self.firestore_emulator_host:
                raise ValueError("Firebase and Firestore emulators are not allowed in production")

            if any(origin == "*" for origin in self.allowed_origins):
                raise ValueError("Production ALLOWED_ORIGINS must not contain unrestricted origins")

            if any("*" in host for host in self.trusted_hosts):
                raise ValueError("Production TRUSTED_HOSTS must contain explicit hostnames")

            if self.demo_mode:
                raise ValueError("DEMO_MODE must be false in production")

            if self.gemini_auth_mode == "api_key" and self.gemini_api_key is None:
                raise ValueError("Production requires GEMINI_API_KEY or GEMINI_AUTH_MODE=vertex_ai")

        if self.app_env in {"staging", "production"} and self.ai_rate_limit_backend != "firestore":
            raise ValueError("Assistant API requires shared rate limiting")

        if self.app_env in {"staging", "production"} and self.api_rate_limit_backend != "firestore":
            raise ValueError("API rate limiting requires the shared Firestore backend")

        return self

    @property
    def app_title(self) -> str:
        """Return the FastAPI title while keeping APP_NAME configurable."""
        return f"{self.app_name} API"


def _is_valid_hostname(hostname: str) -> bool:
    if not hostname or any(character.isspace() for character in hostname):
        return False
    try:
        ip_address(hostname)
        return True
    except ValueError:
        labels = hostname.rstrip(".").split(".")
        return all(
            label
            and len(label) <= 63
            and fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?", label)
            for label in labels
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide validated settings instance."""
    return Settings()
