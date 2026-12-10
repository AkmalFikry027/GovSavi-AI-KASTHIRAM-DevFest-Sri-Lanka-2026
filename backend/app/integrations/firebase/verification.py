"""Official SDK verification boundary; never initializes a separate Firebase app."""

from typing import Any

from firebase_admin import auth, exceptions  # type: ignore[import-untyped]
from google.auth.exceptions import GoogleAuthError

from app.core.exceptions import AuthenticationRequiredError, ServiceUnavailableError
from app.integrations.firebase.provider import FirebaseApp


def verify_firebase_id_token(token: str, *, app: FirebaseApp) -> dict[str, Any]:
    """Verify ID tokens with revocation/disabled checks and zero expiry extension."""
    try:
        claims: dict[str, Any] = auth.verify_id_token(
            token, app=app, check_revoked=True, clock_skew_seconds=0
        )
        return claims
    except (auth.InvalidIdTokenError, auth.UserDisabledError, auth.UserNotFoundError):
        raise AuthenticationRequiredError() from None
    except (exceptions.FirebaseError, GoogleAuthError):
        # Includes CertificateFetchError and typed SDK remote/configuration failures.
        raise ServiceUnavailableError() from None
