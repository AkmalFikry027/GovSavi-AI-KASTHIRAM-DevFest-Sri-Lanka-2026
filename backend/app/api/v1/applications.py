"""Authenticated citizen-owned application draft API."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.core.security.authorization import AuthorizationContext, AuthorizationPolicy, Permission
from app.modules.applications.models import ApplicationDraft, DraftID
from app.modules.applications.schemas import (
    DraftCreateRequest,
    DraftDeleteRequest,
    DraftUpdateRequest,
)
from app.modules.applications.service import ApplicationDraftService
from app.shared.dependencies.applications import get_application_draft_service
from app.shared.dependencies.authorization import (
    get_authorization_context,
    get_authorization_policy,
    require_active_citizen,
)
from app.shared.schemas.domain import CitizenID

router = APIRouter(prefix="/applications", tags=["Applications"])


def _authorize_write(context: AuthorizationContext, policy: AuthorizationPolicy) -> CitizenID:
    active = require_active_citizen(context)
    if active.citizen_id is None:
        from app.core.exceptions import AuthenticationRequiredError

        raise AuthenticationRequiredError()
    policy.require(
        active,
        Permission.APPLICATION_PERSIST_SELF,
        resource_owner_id=active.citizen_id,
    )
    return active.citizen_id


@router.post("/drafts", response_model=ApplicationDraft, status_code=status.HTTP_201_CREATED)
def create_draft(
    payload: DraftCreateRequest,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    service: Annotated[ApplicationDraftService, Depends(get_application_draft_service)],
) -> ApplicationDraft:
    response.headers["Cache-Control"] = "no-store"
    return service.create(
        _authorize_write(context, policy),
        payload.template_id,
        payload.template_version,
        payload.language,
        payload.answers,
    )


@router.get("/drafts", response_model=tuple[ApplicationDraft, ...])
def list_drafts(
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    service: Annotated[ApplicationDraftService, Depends(get_application_draft_service)],
) -> tuple[ApplicationDraft, ...]:
    response.headers["Cache-Control"] = "no-store"
    owner = require_active_citizen(context).citizen_id
    if owner is None:
        from app.core.exceptions import AuthenticationRequiredError

        raise AuthenticationRequiredError()
    return service.list(owner)


@router.get("/drafts/{draft_id}", response_model=ApplicationDraft)
def get_draft(
    draft_id: DraftID,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    service: Annotated[ApplicationDraftService, Depends(get_application_draft_service)],
) -> ApplicationDraft:
    response.headers["Cache-Control"] = "no-store"
    owner = require_active_citizen(context).citizen_id
    if owner is None:
        from app.core.exceptions import AuthenticationRequiredError

        raise AuthenticationRequiredError()
    return service.get(owner, draft_id)


@router.patch("/drafts/{draft_id}", response_model=ApplicationDraft)
def update_draft(
    draft_id: DraftID,
    payload: DraftUpdateRequest,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    service: Annotated[ApplicationDraftService, Depends(get_application_draft_service)],
) -> ApplicationDraft:
    response.headers["Cache-Control"] = "no-store"
    return service.update(
        _authorize_write(context, policy),
        draft_id,
        expected_version=payload.expected_version,
        answers=payload.answers,
        status=payload.status,
    )


@router.delete("/drafts/{draft_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_draft(
    draft_id: DraftID,
    payload: DraftDeleteRequest,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    service: Annotated[ApplicationDraftService, Depends(get_application_draft_service)],
) -> None:
    response.headers["Cache-Control"] = "no-store"
    service.delete(
        _authorize_write(context, policy),
        draft_id,
        expected_version=payload.expected_version,
    )
