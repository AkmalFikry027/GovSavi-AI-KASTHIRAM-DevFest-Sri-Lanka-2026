"""Own identity assurance and synthetic verification API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.api.v1.schemas import IdentityAssuranceResponse
from app.core.exceptions import AuthenticationRequiredError, ResourceNotFoundError
from app.core.security.authorization import (
    AuthorizationContext,
    AuthorizationPolicy,
    Permission,
)
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.auth.service import utc_now
from app.modules.users.repository import CitizenRepository
from app.modules.verification.schemas import VerificationRequest, VerificationResponse
from app.modules.verification.service import SimulatedVerificationService
from app.shared.dependencies.accounts import (
    get_citizen_repository,
    get_simulated_verification_service,
)
from app.shared.dependencies.authorization import (
    get_authorization_policy,
    require_permission,
)
from app.shared.dependencies.rate_limiting import rate_limit

router = APIRouter(tags=["identity"], dependencies=[Depends(rate_limit("identity", "sensitive"))])


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"


@router.get("/accounts/me/identity-assurance", response_model=IdentityAssuranceResponse)
def get_own_identity_assurance(
    response: Response,
    context: Annotated[
        AuthorizationContext,
        Depends(require_permission(Permission.IDENTITY_ASSURANCE_READ_SELF)),
    ],
    repository: Annotated[CitizenRepository, Depends(get_citizen_repository)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
) -> IdentityAssuranceResponse:
    principal = _principal(context)
    records = repository.get_self(principal.firebase_uid)
    if records is None:
        raise ResourceNotFoundError()
    current = AuthorizationContext.from_account_records(principal, records)
    policy.require(current, Permission.IDENTITY_ASSURANCE_READ_SELF)
    _no_store(response)
    return IdentityAssuranceResponse.from_assurance(records.assurance, at=utc_now())


@router.post(
    "/accounts/me/identity-assurance/simulations",
    response_model=VerificationResponse,
)
def simulate_own_identity_verification(
    payload: VerificationRequest,
    response: Response,
    context: Annotated[
        AuthorizationContext,
        Depends(require_permission(Permission.IDENTITY_VERIFY_SIMULATED)),
    ],
    service: Annotated[SimulatedVerificationService, Depends(get_simulated_verification_service)],
) -> VerificationResponse:
    _no_store(response)
    return service.verify(_principal(context), payload)


def _principal(context: AuthorizationContext) -> AuthenticatedPrincipal:
    if context.principal is None:
        raise AuthenticationRequiredError()
    return context.principal
