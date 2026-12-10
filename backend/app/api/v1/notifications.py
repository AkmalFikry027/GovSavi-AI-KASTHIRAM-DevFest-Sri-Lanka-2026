"""Private in-app notifications for citizen application lifecycle events."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.core.exceptions import AuthenticationRequiredError
from app.core.security.authorization import AuthorizationContext
from app.modules.notifications.models import (
    NotificationListResponse,
    NotificationPreferencesResponse,
    NotificationPreferencesUpdate,
    NotificationReadResponse,
)
from app.modules.notifications.service import NotificationService
from app.shared.dependencies.authorization import (
    get_authorization_context,
    require_active_citizen,
)
from app.shared.dependencies.notifications import get_notification_service
from app.shared.dependencies.rate_limiting import rate_limit
from app.shared.schemas.domain import CitizenID, SupportedLanguage

router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"],
    dependencies=[Depends(rate_limit("notifications", "public"))],
)


def _owner(context: AuthorizationContext) -> CitizenID:
    active = require_active_citizen(context)
    if active.citizen_id is None:
        raise AuthenticationRequiredError()
    return active.citizen_id


@router.get("", response_model=NotificationListResponse)
def list_notifications(
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    service: Annotated[NotificationService, Depends(get_notification_service)],
    lang: Annotated[SupportedLanguage, Query()] = SupportedLanguage.ENGLISH,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> NotificationListResponse:
    response.headers["Cache-Control"] = "no-store"
    return service.list(_owner(context), language=lang, limit=limit, offset=offset)


@router.get("/preferences", response_model=NotificationPreferencesResponse)
def get_notification_preferences(
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    service: Annotated[NotificationService, Depends(get_notification_service)],
) -> NotificationPreferencesResponse:
    response.headers["Cache-Control"] = "no-store"
    return service.get_preferences(_owner(context))


@router.patch(
    "/preferences",
    response_model=NotificationPreferencesResponse,
    dependencies=[Depends(rate_limit("notification_updates", "write"))],
)
def update_notification_preferences(
    payload: NotificationPreferencesUpdate,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    service: Annotated[NotificationService, Depends(get_notification_service)],
) -> NotificationPreferencesResponse:
    response.headers["Cache-Control"] = "no-store"
    return service.update_preferences(_owner(context), payload)


@router.post(
    "/{notification_id}/read",
    response_model=NotificationReadResponse,
    dependencies=[Depends(rate_limit("notification_updates", "write"))],
)
def mark_notification_read(
    notification_id: str,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    service: Annotated[NotificationService, Depends(get_notification_service)],
) -> NotificationReadResponse:
    response.headers["Cache-Control"] = "no-store"
    return service.mark_read(_owner(context), notification_id)
