"""Lazy Firebase Admin application initialization with explicit project isolation."""

from collections.abc import Callable, Mapping
from hashlib import sha256
from typing import Protocol, cast

from starlette.requests import Request

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError
from app.integrations._configuration import (
    validate_emulator_endpoint,
)
from app.integrations.google_credentials import load_google_credentials

_AUTH_EMULATOR_ENV = "FIREBASE_AUTH_EMULATOR_HOST"


class FirebaseApp(Protocol):
    """Minimal Firebase Admin application surface used by this provider."""

    @property
    def project_id(self) -> str | None: ...


class FirebaseAdminSDK(Protocol):
    """Testable subset of the Firebase Admin module."""

    def get_app(self, name: str) -> FirebaseApp: ...

    def initialize_app(
        self,
        credential: object,
        options: Mapping[str, object],
        name: str,
    ) -> FirebaseApp: ...


class FirebaseAppProvider:
    """Create or safely reuse one Firebase Admin app when explicitly requested."""

    def __init__(
        self,
        settings: Settings,
        *,
        sdk: FirebaseAdminSDK | None = None,
        credential_factory: Callable[[], object] | None = None,
        app_name: str | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        self._settings = settings
        self._sdk = sdk
        self._credential_factory = credential_factory
        self._app_name = app_name
        self._environ = environ

    def get_app(self) -> FirebaseApp:
        """Lazily initialize an app, reusing an existing app only for this project."""
        project_id = self._settings.firebase_project_id
        if not project_id:
            raise ServiceUnavailableError()

        emulator_host = validate_emulator_endpoint(
            self._settings,
            variable=_AUTH_EMULATOR_ENV,
            configured_host=self._settings.firebase_auth_emulator_host,
            environ=self._environ,
        )
        try:
            sdk, credential_factory = self._load_dependencies(emulator_host)
            app_name = self._app_name or self._registered_app_name(project_id, emulator_host)
            try:
                app = sdk.get_app(app_name)
            except ValueError:
                try:
                    app = sdk.initialize_app(
                        credential=credential_factory(),
                        options={"projectId": project_id},
                        name=app_name,
                    )
                except ValueError:
                    app = sdk.get_app(app_name)
            if app.project_id != project_id:
                raise ServiceUnavailableError()
            return app
        except ServiceUnavailableError:
            raise
        except Exception:
            raise ServiceUnavailableError() from None

    def _load_dependencies(
        self,
        emulator_host: str | None,
    ) -> tuple[FirebaseAdminSDK, Callable[[], object]]:
        if self._sdk is not None:
            if self._credential_factory is None:
                raise ServiceUnavailableError()
            return self._sdk, self._credential_factory
        try:
            import firebase_admin  # type: ignore[import-untyped]
        except Exception:
            raise ServiceUnavailableError() from None

        if self._credential_factory is not None:
            credential_factory = self._credential_factory
        elif emulator_host is not None:
            from google.auth.credentials import AnonymousCredentials

            credential_factory = AnonymousCredentials
        else:

            def credential_factory() -> object:
                return load_google_credentials(self._settings)

        return (
            cast(FirebaseAdminSDK, firebase_admin),
            credential_factory,
        )

    def _registered_app_name(self, project_id: str, emulator_host: str | None) -> str:
        target = f"{self._settings.app_env}|{project_id}|{emulator_host or 'adc'}"
        suffix = sha256(target.encode("utf-8")).hexdigest()[:16]
        return f"govsavi-{suffix}"


def get_firebase_provider(
    request: Request,
) -> FirebaseAppProvider:
    """Return the app-scoped provider without initializing Firebase."""
    provider = getattr(request.app.state, "firebase_provider", None)
    if not isinstance(provider, FirebaseAppProvider):
        raise ServiceUnavailableError()
    return provider
