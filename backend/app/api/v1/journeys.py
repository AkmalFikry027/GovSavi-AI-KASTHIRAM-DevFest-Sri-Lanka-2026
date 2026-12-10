"""Journey preview and citizen-owned saved journey APIs."""

from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Response, status

from app.core.exceptions import AuthenticationRequiredError, ResourceNotFoundError
from app.core.security.authorization import AuthorizationContext, AuthorizationPolicy, Permission
from app.modules.journeys.models import JourneyPreview
from app.modules.journeys.repository import SavedJourneyRepository
from app.modules.journeys.saved_models import JourneyProgressPatch, SavedJourney
from app.modules.journeys.schemas import JourneyPreviewRequest
from app.modules.journeys.service import JourneyPreviewService
from app.shared.dependencies.authorization import (
    get_authorization_context,
    get_authorization_policy,
    require_active_citizen,
    require_permission,
)
from app.shared.dependencies.journeys import (
    get_journey_preview_service,
    get_saved_journey_repository,
)
from app.shared.dependencies.rate_limiting import rate_limit
from app.shared.schemas.domain import CitizenID

router = APIRouter(
    prefix="/journeys",
    tags=["Journey Planner"],
    dependencies=[Depends(rate_limit("journeys", "public"))],
)


@router.post("/preview", response_model=JourneyPreview)
async def create_journey_preview(
    payload: JourneyPreviewRequest,
    service: Annotated[JourneyPreviewService, Depends(get_journey_preview_service)],
    _access: Annotated[
        AuthorizationContext, Depends(require_permission(Permission.PUBLIC_SERVICE_DISCOVERY))
    ],
) -> JourneyPreview:
    return await service.create_preview(payload.service_id, payload.language)


def _owner(context: AuthorizationContext) -> CitizenID:
    context = require_active_citizen(context)
    if context.citizen_id is None:
        raise AuthenticationRequiredError()
    return context.citizen_id


def _authorize_write(context: AuthorizationContext, policy: AuthorizationPolicy) -> CitizenID:
    owner = _owner(context)
    policy.require(
        context, Permission.APPLICATION_PERSIST_SELF, resource_owner_id=context.citizen_id
    )
    return owner


@router.post(
    "",
    response_model=SavedJourney,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("journey_creation", "write"))],
)
async def save_journey(
    payload: JourneyPreviewRequest,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    preview: Annotated[JourneyPreviewService, Depends(get_journey_preview_service)],
    repository: Annotated[SavedJourneyRepository, Depends(get_saved_journey_repository)],
) -> SavedJourney:
    owner = _authorize_write(context, policy)
    now = datetime.now(UTC)
    journey = SavedJourney(
        journey_id=str(uuid4()),
        owner_id=owner,
        preview=await preview.create_preview(payload.service_id, payload.language),
        created_at=now,
        updated_at=now,
    )
    response.headers["Cache-Control"] = "no-store"
    return repository.create(journey)


@router.get("", response_model=tuple[SavedJourney, ...])
def list_saved_journeys(
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    repository: Annotated[SavedJourneyRepository, Depends(get_saved_journey_repository)],
) -> tuple[SavedJourney, ...]:
    response.headers["Cache-Control"] = "no-store"
    return repository.list(_owner(context))


@router.get("/{journey_id}", response_model=SavedJourney)
def get_saved_journey(
    journey_id: str,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    repository: Annotated[SavedJourneyRepository, Depends(get_saved_journey_repository)],
) -> SavedJourney:
    item = repository.get(_owner(context), journey_id)
    if item is None:
        raise ResourceNotFoundError()
    response.headers["Cache-Control"] = "no-store"
    return item


@router.patch("/{journey_id}/progress", response_model=SavedJourney)
def update_saved_journey(
    journey_id: str,
    payload: JourneyProgressPatch,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    repository: Annotated[SavedJourneyRepository, Depends(get_saved_journey_repository)],
) -> SavedJourney:
    owner = _authorize_write(context, policy)
    response.headers["Cache-Control"] = "no-store"
    return repository.update(owner, journey_id, payload)
