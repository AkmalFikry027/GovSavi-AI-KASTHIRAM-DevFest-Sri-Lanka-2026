"""Public, non-persistent journey preview API."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.security.authorization import Permission
from app.modules.journeys.models import JourneyPreview
from app.modules.journeys.schemas import JourneyPreviewRequest
from app.modules.journeys.service import JourneyPreviewService
from app.shared.dependencies.authorization import require_permission
from app.shared.dependencies.journeys import get_journey_preview_service

router = APIRouter(
    prefix="/journeys",
    tags=["Journey Planner"],
    dependencies=[Depends(require_permission(Permission.PUBLIC_SERVICE_DISCOVERY))],
)


@router.post("/preview", response_model=JourneyPreview)
async def create_journey_preview(
    payload: JourneyPreviewRequest,
    service: Annotated[JourneyPreviewService, Depends(get_journey_preview_service)],
) -> JourneyPreview:
    return await service.create_preview(payload.service_id, payload.language)
