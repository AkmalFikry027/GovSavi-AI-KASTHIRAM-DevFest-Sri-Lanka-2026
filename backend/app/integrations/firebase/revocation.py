"""Firebase Admin refresh-token revocation adapter; never logs UIDs or SDK errors."""

from collections.abc import Callable

from app.core.exceptions import ServiceUnavailableError
from app.integrations.firebase.provider import FirebaseAppProvider
from app.shared.schemas.domain import FirebaseUID


class FirebaseSessionRevoker:
    def __init__(
        self,
        provider: FirebaseAppProvider,
        *,
        revoke: Callable[[str, object], None] | None = None,
    ) -> None:
        self._provider = provider
        self._revoke = revoke

    def revoke_all(self, uid: FirebaseUID) -> None:
        app = self._provider.get_app()
        if not app.project_id:
            raise ServiceUnavailableError()
        try:
            revoke = self._revoke or _firebase_revoke()
            revoke(uid, app)
        except ServiceUnavailableError:
            raise
        except Exception as error:
            if _is_firebase_error(error):
                raise ServiceUnavailableError() from None
            raise


def _firebase_revoke() -> Callable[[str, object], None]:
    try:
        from firebase_admin import auth  # type: ignore[import-untyped]
    except Exception:
        raise ServiceUnavailableError() from None

    def revoke(uid: str, app: object) -> None:
        auth.revoke_refresh_tokens(uid, app=app)

    return revoke


def _is_firebase_error(error: Exception) -> bool:
    try:
        from firebase_admin.exceptions import FirebaseError  # type: ignore[import-untyped]
    except Exception:
        return False
    return isinstance(error, FirebaseError)
