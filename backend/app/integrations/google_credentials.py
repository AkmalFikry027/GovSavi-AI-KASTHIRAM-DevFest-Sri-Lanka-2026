"""Lazy Application Default Credentials loading for Google Cloud integrations."""

from __future__ import annotations

from typing import cast

from google.auth.credentials import Credentials

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError
from app.integrations._configuration import validate_process_setting

_CLOUD_PLATFORM_SCOPE = "https://www.googleapis.com/auth/cloud-platform"
_APPLICATION_CREDENTIALS_ENV = "GOOGLE_APPLICATION_CREDENTIALS"


def load_google_credentials(settings: Settings) -> Credentials:
    """Load configured file credentials or ADC only when a provider is requested."""
    try:
        import google.auth

        if settings.google_application_credentials is not None:
            credentials, _ = google.auth.load_credentials_from_file(
                settings.google_application_credentials.get_secret_value(),
                scopes=[_CLOUD_PLATFORM_SCOPE],
            )
            return cast(Credentials, credentials)
        validate_process_setting(
            variable=_APPLICATION_CREDENTIALS_ENV,
            configured_value=None,
        )
        credentials, _ = google.auth.default(scopes=[_CLOUD_PLATFORM_SCOPE])
        return credentials
    except Exception:
        raise ServiceUnavailableError() from None
