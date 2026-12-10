"""Citizen-owned demonstration wallet for synthetic references and receipts."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.core.exceptions import AuthenticationRequiredError
from app.core.security.authorization import AuthorizationContext, AuthorizationPolicy, Permission
from app.modules.identity.models import IdentityAssurance
from app.modules.identity.wallet import (
    DemonstrationWalletResponse,
    DemonstrationWalletService,
    WalletDocumentRemovalResponse,
)
from app.shared.dependencies.authorization import (
    get_authorization_context,
    get_authorization_policy,
    require_active_citizen,
)
from app.shared.dependencies.rate_limiting import rate_limit
from app.shared.dependencies.wallet import get_demonstration_wallet_service
from app.shared.schemas.domain import CitizenID, SupportedLanguage

router = APIRouter(
    prefix="/wallet",
    tags=["Demonstration Wallet"],
    dependencies=[Depends(rate_limit("wallet", "sensitive"))],
)


def _owner(context: AuthorizationContext) -> tuple[CitizenID, IdentityAssurance]:
    active = require_active_citizen(context)
    if active.citizen_id is None or active.assurance is None:
        raise AuthenticationRequiredError()
    return active.citizen_id, active.assurance


@router.get("", response_model=DemonstrationWalletResponse)
def get_demonstration_wallet(
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    service: Annotated[
        DemonstrationWalletService,
        Depends(get_demonstration_wallet_service),
    ],
    lang: Annotated[
        SupportedLanguage,
        Query(description="Response language: en, si, or ta"),
    ] = SupportedLanguage.ENGLISH,
) -> DemonstrationWalletResponse:
    owner, assurance = _owner(context)
    response.headers["Cache-Control"] = "no-store"
    return service.get(owner, assurance, lang)


@router.delete(
    "/documents/{draft_id}/{document_id}/{reference_id}",
    response_model=WalletDocumentRemovalResponse,
)
def remove_wallet_document_reference(
    draft_id: str,
    document_id: str,
    reference_id: str,
    response: Response,
    expected_version: Annotated[int, Query(ge=1)],
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    service: Annotated[
        DemonstrationWalletService,
        Depends(get_demonstration_wallet_service),
    ],
) -> WalletDocumentRemovalResponse:
    active = require_active_citizen(context)
    owner, _assurance = _owner(context)
    policy.require(
        active,
        Permission.APPLICATION_PERSIST_SELF,
        resource_owner_id=owner,
    )
    response.headers["Cache-Control"] = "no-store"
    updated = service.remove_document_reference(
        owner,
        draft_id,
        document_id,
        reference_id,
        expected_version=expected_version,
    )
    return WalletDocumentRemovalResponse(
        draft_id=updated.draft_id,
        draft_version=updated.version,
        removed_reference_id=reference_id,
        disclaimer="Synthetic demonstration reference removed; no official document was affected.",
    )
