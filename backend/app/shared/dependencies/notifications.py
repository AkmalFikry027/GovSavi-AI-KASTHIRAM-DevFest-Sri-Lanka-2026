"""Notification repository and service dependency wiring."""

from typing import Annotated

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.db.firestore import FirestoreClientProvider, get_firestore_provider
from app.modules.notifications.firestore_repository import FirestoreNotificationRepository
from app.modules.notifications.repository import (
    InMemoryNotificationRepository,
    NotificationRepository,
)
from app.modules.notifications.service import NotificationService

_memory_notifications = InMemoryNotificationRepository()


def get_notification_repository(
    settings: Annotated[Settings, Depends(get_settings)],
    provider: Annotated[FirestoreClientProvider, Depends(get_firestore_provider)],
) -> NotificationRepository:
    if settings.app_env == "production" or settings.draft_storage_backend == "firestore":
        return FirestoreNotificationRepository(provider)
    return _memory_notifications


def get_notification_service(
    repository: Annotated[NotificationRepository, Depends(get_notification_repository)],
) -> NotificationService:
    return NotificationService(repository)
