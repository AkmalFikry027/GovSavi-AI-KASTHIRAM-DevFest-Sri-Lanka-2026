"""Opt-in authorization context/policy dependencies for future protected routes."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends

from app.core.exceptions import AuthenticationRequiredError, PermissionDeniedError
from app.core.security.authorization import (
    AuthorizationActorType,
    AuthorizationContext,
    AuthorizationPolicy,
    Permission,
)
from app.core.security.safety_policy import SafetyPolicy, get_safety_policy
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.users.repository import CitizenRepository
from app.shared.dependencies.accounts import get_citizen_repository
from app.shared.dependencies.authentication import optional_authentication
from app.shared.schemas.domain import AccountRole, AccountStatus


def get_authorization_context(
    principal: Annotated[AuthenticatedPrincipal | None, Depends(optional_authentication)],
    repository: Annotated[CitizenRepository, Depends(get_citizen_repository)],
) -> AuthorizationContext:
    """Resolve only the UID binding belonging to the verified request principal."""
    if principal is None:
        return AuthorizationContext.guest()
    records = repository.get_self(principal.firebase_uid)
    if records is None:
        return AuthorizationContext.authenticated(principal)
    return AuthorizationContext.from_account_records(principal, records)


def get_authorization_policy(
    safety_policy: Annotated[SafetyPolicy, Depends(get_safety_policy)],
) -> AuthorizationPolicy:
    """Build request-scoped deterministic policy from existing safety/config state."""
    return AuthorizationPolicy(safety_policy)


def require_permission(permission: Permission) -> Callable[..., AuthorizationContext]:
    """Create an opt-in FastAPI dependency for one statically selected permission."""

    def dependency(
        context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
        policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    ) -> AuthorizationContext:
        return policy.require(context, permission)

    dependency.__name__ = f"require_{permission.name.lower()}"
    return dependency


def require_active_citizen(context: AuthorizationContext) -> AuthorizationContext:
    """Enforce an initialized active citizen context without role escalation."""
    if context.principal is None:
        raise AuthenticationRequiredError()
    if (
        context.actor_type is not AuthorizationActorType.CITIZEN
        or context.account_status is not AccountStatus.ACTIVE
        or context.roles != frozenset({AccountRole.CITIZEN})
    ):
        raise PermissionDeniedError()
    return context
