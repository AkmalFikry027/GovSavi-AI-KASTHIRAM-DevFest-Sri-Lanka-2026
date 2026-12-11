"""Public Life Navigator API routes."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.exceptions import ResourceNotFoundError
from app.core.security.authorization import Permission
from app.modules.life_navigator.schemas import (
    LifeEventListResponse,
    LifeEventResponse,
    LifeNavigatorDetectionResponse,
    LifeNavigatorRequest,
)
from app.modules.life_navigator.service import LifeNavigatorService
from app.shared.dependencies.authorization import require_permission
from app.shared.dependencies.life_navigator import get_life_navigator_service
from app.shared.dependencies.rate_limiting import rate_limit
from app.shared.schemas.domain import SupportedLanguage

router = APIRouter(
    prefix="/life-navigator",
    tags=["Life Navigator"],
    dependencies=[
        Depends(require_permission(Permission.PUBLIC_SERVICE_DISCOVERY)),
        Depends(rate_limit("life_navigator", "public")),
    ],
)


@router.get("/events", response_model=LifeEventListResponse)
async def list_life_events(
    service: Annotated[LifeNavigatorService, Depends(get_life_navigator_service)],
    lang: SupportedLanguage = SupportedLanguage.ENGLISH,
) -> LifeEventListResponse:
    return await service.list_events(lang)


@router.get("/events/{event_id}", response_model=LifeEventResponse)
async def get_life_event(
    event_id: str,
    service: Annotated[LifeNavigatorService, Depends(get_life_navigator_service)],
    lang: SupportedLanguage = SupportedLanguage.ENGLISH,
) -> LifeEventResponse:
    result = await service.get_event(event_id, lang)
    if result is None:
        raise ResourceNotFoundError()
    return result


@router.post("/detect", response_model=LifeNavigatorDetectionResponse)
async def detect_life_event(
    payload: LifeNavigatorRequest,
    service: Annotated[LifeNavigatorService, Depends(get_life_navigator_service)],
) -> LifeNavigatorDetectionResponse:
    return await service.detect(payload.query, payload.lang)
