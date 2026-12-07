"""Lazy Firestore client creation with explicit project and emulator isolation."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from threading import Lock
from typing import TYPE_CHECKING, Any, cast

from starlette.requests import Request

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError
from app.integrations._configuration import validate_emulator_endpoint
from app.integrations.google_credentials import load_google_credentials

if TYPE_CHECKING:
    from google.cloud.firestore import Client as FirestoreClient

_EMULATOR_ENV = "FIRESTORE_EMULATOR_HOST"


class FirestoreClientProvider:
    """Lazily create and own one Firestore client for a dependency lifetime."""

    def __init__(
        self,
        settings: Settings,
        *,
        client_factory: Callable[..., FirestoreClient] | None = None,
        credentials_factory: Callable[[Settings], object] | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        self._settings = settings
        self._client_factory = client_factory
        self._credentials_factory = credentials_factory or load_google_credentials
        self._environ = environ
        self._client: FirestoreClient | None = None
        self._client_lock = Lock()

    def get_client(self) -> FirestoreClient:
        """Create a client only when requested, reusing it for this provider."""
        with self._client_lock:
            if self._client is not None:
                return self._client

            project_id = self._settings.google_cloud_project or self._settings.firebase_project_id
            if not project_id or not self._settings.firestore_database_id:
                raise ServiceUnavailableError()

            emulator_host = validate_emulator_endpoint(
                self._settings,
                variable=_EMULATOR_ENV,
                configured_host=self._settings.firestore_emulator_host,
                environ=self._environ,
            )
            try:
                credentials: object
                if emulator_host is not None:
                    from google.auth.credentials import AnonymousCredentials

                    credentials = AnonymousCredentials()
                else:
                    credentials = self._credentials_factory(self._settings)
                client_factory = self._client_factory or _default_client_factory()
                self._client = client_factory(
                    project=project_id,
                    database=self._settings.firestore_database_id,
                    credentials=credentials,
                )
                return self._client
            except ServiceUnavailableError:
                raise
            except Exception:
                raise ServiceUnavailableError() from None

    def close(self) -> None:
        """Close the provider-owned client once, if it was initialized."""
        with self._client_lock:
            client = self._client
            self._client = None
            if client is not None:
                try:
                    client.close()
                except Exception:
                    raise ServiceUnavailableError() from None


def _default_client_factory() -> Callable[..., FirestoreClient]:
    try:
        from google.cloud.firestore import Client
    except Exception:
        raise ServiceUnavailableError() from None
    # FirestoreClient is imported only for static checking, so don't evaluate it
    # as a runtime cast argument in this lazy-loading boundary.
    return cast(Callable[..., Any], Client)


def get_firestore_provider(
    request: Request,
) -> FirestoreClientProvider:
    """Return the app-scoped lazy provider; its client closes during app shutdown."""
    provider = getattr(request.app.state, "firestore_provider", None)
    if not isinstance(provider, FirestoreClientProvider):
        raise ServiceUnavailableError()
    return provider
