"""FastAPI dependency adapters for shared API rate limiting."""

from collections.abc import Awaitable, Callable
from typing import Annotated, Literal

from fastapi import Depends, Request

from app.core.exceptions import ServiceUnavailableError
from app.core.security.authorization import AuthorizationContext
from app.core.security.rate_limiting import ApiRateLimiter
from app.shared.dependencies.authorization import get_authorization_context


def get_api_rate_limiter(request: Request) -> ApiRateLimiter:
    limiter = getattr(request.app.state, "api_rate_limiter", None)
    if not isinstance(limiter, ApiRateLimiter):
        raise ServiceUnavailableError()
    return limiter


def rate_limit(
    category: str,
    tier: Literal["public", "write", "sensitive"],
) -> Callable[..., Awaitable[None]]:
    """Return a dependency using only verified UID or the ASGI peer address.

    Forwarded headers are deliberately ignored because requests can supply them
    directly unless the deployment explicitly authenticates a proxy boundary.
    """

    async def enforce(
        request: Request,
        context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
        limiter: Annotated[ApiRateLimiter, Depends(get_api_rate_limiter)],
    ) -> None:
        principal = context.principal
        if principal is not None:
            subject = f"uid:{principal.firebase_uid}"
        else:
            client = request.client
            subject = f"ip:{client.host if client is not None else 'unknown'}"
        await limiter.consume(subject, limiter.policy(category, tier))

    return enforce
