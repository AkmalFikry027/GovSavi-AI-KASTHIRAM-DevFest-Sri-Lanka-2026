"""ID token verification and recent-authentication checks, without account storage."""

from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from typing import Any

from pydantic import TypeAdapter, ValidationError

from app.core.exceptions import AuthenticationRequiredError, ServiceUnavailableError
from app.integrations.firebase.provider import FirebaseAppProvider
from app.integrations.firebase.verification import verify_firebase_id_token
from app.modules.auth.bearer import validate_id_token_value
from app.modules.auth.models import AuthenticatedPrincipal
from app.shared.schemas.domain import REAUTHENTICATION_FRESHNESS, UTCTimestamp

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


def _numeric_date(value: object) -> datetime:
    if type(value) is not int or value < 0:
        raise ValueError("Invalid NumericDate")
    return datetime.fromtimestamp(value, UTC)


class FirebaseTokenVerifier:
    """Stateless verifier using the app-scoped provider; no positive result cache."""

    def __init__(self, provider: FirebaseAppProvider, *, clock: Clock = utc_now) -> None:
        self._provider = provider
        self._clock = clock

    def verify(self, token: str) -> AuthenticatedPrincipal:
        # The service also rejects unsafe direct calls before entering the SDK.
        token = validate_id_token_value(token)
        app = self._provider.get_app()
        if not app.project_id:
            raise ServiceUnavailableError()
        claims = verify_firebase_id_token(token, app=app)
        now = TypeAdapter(UTCTimestamp).validate_python(self._clock())
        try:
            return _principal_from_claims(claims, project_id=app.project_id, now=now)
        except (ValidationError, ValueError, OverflowError, OSError):
            # No SDK/claim values enter public exceptions or application logs.
            raise AuthenticationRequiredError() from None


def _principal_from_claims(
    claims: Mapping[str, Any], *, project_id: str, now: datetime
) -> AuthenticatedPrincipal:
    if not isinstance(claims, Mapping):
        raise ValueError("Invalid claims")
    uid = claims.get("uid")
    if not isinstance(uid, str) or uid != claims.get("sub"):
        raise ValueError("Invalid subject")
    if claims.get("aud") != project_id or claims.get("iss") != (
        f"https://securetoken.google.com/{project_id}"
    ):
        raise ValueError("Invalid project context")
    firebase = claims.get("firebase")
    if not isinstance(firebase, Mapping) or firebase.get("tenant") is not None:
        raise ValueError("Unsupported authentication context")
    if firebase.get("sign_in_provider") != "password":
        raise ValueError("Unsupported sign-in provider")
    principal = AuthenticatedPrincipal(
        firebase_uid=uid,
        issued_at=_numeric_date(claims.get("iat")),
        expires_at=_numeric_date(claims.get("exp")),
        auth_time=_numeric_date(claims.get("auth_time")),
        sign_in_provider="password",
    )
    if principal.issued_at > now or principal.auth_time > now or principal.expires_at <= now:
        raise ValueError("Unacceptable token timestamps")
    return principal


def require_recent_authentication(
    principal: AuthenticatedPrincipal, *, clock: Clock = utc_now
) -> AuthenticatedPrincipal:
    """Accept auth age <= five minutes, never refresh age; also reject expired tokens."""
    now = TypeAdapter(UTCTimestamp).validate_python(clock())
    # Revalidate snapshots so missing/malformed times cannot pass this high-risk gate.
    try:
        validated = AuthenticatedPrincipal.model_validate(principal.model_dump())
    except ValidationError:
        raise AuthenticationRequiredError() from None
    if not (
        validated.issued_at <= now < validated.expires_at
        and validated.auth_time <= now
        and now - validated.auth_time <= REAUTHENTICATION_FRESHNESS
    ):
        raise AuthenticationRequiredError()
    return validated
