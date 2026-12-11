"""Authenticated account-session API operations."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.core.exceptions import AuthenticationRequiredError
from app.core.security.authorization import AuthorizationContext, Permission
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.auth.revocation import SessionRevocationService
from app.modules.auth.schemas import SessionRevocationRequest
from app.shared.dependencies.authentication import get_session_revocation_service
from app.shared.dependencies.authorization import require_permission
from app.shared.dependencies.rate_limiting import rate_limit

router = APIRouter(
    tags=["authentication"], dependencies=[Depends(rate_limit("authentication", "sensitive"))]
)


@router.post("/auth/sessions/revoke", status_code=status.HTTP_204_NO_CONTENT)
def revoke_own_sessions(
    payload: SessionRevocationRequest,
    context: Annotated[
        AuthorizationContext, Depends(require_permission(Permission.SESSION_REVOKE_SELF))
    ],
    service: Annotated[SessionRevocationService, Depends(get_session_revocation_service)],
) -> Response:
    del payload
    service.revoke_all(_principal(context))
    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
        headers={"Cache-Control": "no-store", "Pragma": "no-cache"},
    )


def _principal(context: AuthorizationContext) -> AuthenticatedPrincipal:
    if context.principal is None:
        raise AuthenticationRequiredError()
    return context.principal
