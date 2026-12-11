"""Bounded Bearer extraction from the sole allowed credential source."""

import re

from starlette.requests import Request

from app.core.exceptions import AuthenticationRequiredError

# 8 KiB allows Firebase ID tokens with custom claims without unbounded parsing.
MAX_ID_TOKEN_BYTES = 8192
_BEARER = re.compile(r"(?i:Bearer) +([A-Za-z0-9._~+/-]+=*)", re.ASCII)


def extract_bearer_token(request: Request) -> str | None:
    """None means no Authorization header; supplied malformed credentials always fail."""
    # Explicit token query parameters are forbidden, including on optional routes.
    if any(key in request.query_params for key in ("access_token", "id_token", "token")):
        raise AuthenticationRequiredError()
    values = request.headers.getlist("authorization")
    if not values:
        return None
    if len(values) != 1 or len(values[0]) > MAX_ID_TOKEN_BYTES + 7:
        raise AuthenticationRequiredError()
    match = _BEARER.fullmatch(values[0])
    if match is None or len(match[1]) > MAX_ID_TOKEN_BYTES:
        raise AuthenticationRequiredError()
    return validate_id_token_value(match[1])


def validate_id_token_value(token: str) -> str:
    """Bound direct service calls too; token authenticity remains the SDK's job."""
    if (
        not isinstance(token, str)
        or not token
        or len(token) > MAX_ID_TOKEN_BYTES
        or re.fullmatch(r"[A-Za-z0-9._~+/-]+=*", token, re.ASCII) is None
    ):
        raise AuthenticationRequiredError()
    return token
