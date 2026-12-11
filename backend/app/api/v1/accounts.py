"""Authenticated self-service account and profile API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.core.security.authorization import AuthorizationContext, Permission
from app.core.security.safety_policy import SafetyPolicy, get_safety_policy
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.users.repository import CitizenRepository
from app.modules.users.schemas import (
    AccountInitializeRequest,
    AccountResponse,
    DeletionRequest,
    DeletionRequestResponse,
    ProfileResponse,
    ProfileUpdateRequest,
)
from app.modules.users.service import CitizenAccountService
from app.shared.dependencies.accounts import (
    get_citizen_account_service,
    get_citizen_repository,
)
from app.shared.dependencies.authorization import require_permission
from app.shared.dependencies.rate_limiting import rate_limit

router = APIRouter(tags=["accounts"], dependencies=[Depends(rate_limit("accounts", "sensitive"))])


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"


@router.post("/accounts/me", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
def initialize_account(
    payload: AccountInitializeRequest,
    response: Response,
    context: Annotated[
        AuthorizationContext, Depends(require_permission(Permission.ACCOUNT_INITIALIZE))
    ],
    repository: Annotated[CitizenRepository, Depends(get_citizen_repository)],
    service: Annotated[CitizenAccountService, Depends(get_citizen_account_service)],
) -> AccountResponse:
    principal = _principal(context)
    was_initialized = repository.get_self(principal.firebase_uid) is not None
    service.initialize(
        principal,
        language=payload.preferred_language,
        preferred_display_name=payload.preferred_display_name,
        accessibility_preferences=payload.accessibility_preferences,
    )
    summary = service.get_account_summary(principal)
    response.status_code = status.HTTP_200_OK if was_initialized else status.HTTP_201_CREATED
    _no_store(response)
    return summary


@router.get("/accounts/me", response_model=AccountResponse)
def get_own_account(
    response: Response,
    context: Annotated[
        AuthorizationContext, Depends(require_permission(Permission.ACCOUNT_READ_SELF))
    ],
    service: Annotated[CitizenAccountService, Depends(get_citizen_account_service)],
) -> AccountResponse:
    _no_store(response)
    return service.get_account_summary(_principal(context))


@router.patch("/accounts/me/profile", response_model=ProfileResponse)
def update_own_profile(
    payload: ProfileUpdateRequest,
    response: Response,
    context: Annotated[
        AuthorizationContext, Depends(require_permission(Permission.PROFILE_UPDATE_SELF))
    ],
    service: Annotated[CitizenAccountService, Depends(get_citizen_account_service)],
) -> ProfileResponse:
    _no_store(response)
    return service.update_profile(_principal(context), payload)


@router.post(
    "/accounts/me/deletion-requests",
    response_model=DeletionRequestResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def request_own_account_deletion(
    payload: DeletionRequest,
    response: Response,
    context: Annotated[
        AuthorizationContext,
        Depends(require_permission(Permission.ACCOUNT_DELETE_REQUEST_SELF)),
    ],
    service: Annotated[CitizenAccountService, Depends(get_citizen_account_service)],
    safety_policy: Annotated[SafetyPolicy, Depends(get_safety_policy)],
) -> DeletionRequestResponse:
    del payload
    _no_store(response)
    return service.request_deletion(_principal(context), safety_policy=safety_policy)


def _principal(context: AuthorizationContext) -> AuthenticatedPrincipal:
    if context.principal is None:
        # The permission dependency enforces this invariant; retain a local guard.
        from app.core.exceptions import AuthenticationRequiredError

        raise AuthenticationRequiredError()
    return context.principal
