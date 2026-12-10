"""Storage contract and in-memory implementation for citizen notifications."""

from datetime import UTC, datetime
from threading import RLock
from typing import Protocol

from app.core.exceptions import ResourceConflictError, ResourceNotFoundError
from app.modules.notifications.models import NotificationPreferences, NotificationRecord
from app.shared.schemas.domain import CitizenID


class NotificationRepository(Protocol):
    def create_once(self, record: NotificationRecord) -> NotificationRecord: ...
    def list(
        self, owner_id: CitizenID, limit: int, offset: int
    ) -> tuple[tuple[NotificationRecord, ...], int]: ...
    def unread_count(self, owner_id: CitizenID) -> int: ...
    def mark_read(self, owner_id: CitizenID, notification_id: str) -> NotificationRecord: ...
    def get_preferences(self, owner_id: CitizenID) -> NotificationPreferences | None: ...
    def update_preferences(
        self,
        owner_id: CitizenID,
        *,
        expected_version: int,
        in_app_enabled: bool,
        application_updates: bool,
    ) -> NotificationPreferences: ...


class InMemoryNotificationRepository:
    def __init__(self) -> None:
        self._records: dict[str, NotificationRecord] = {}
        self._preferences: dict[CitizenID, NotificationPreferences] = {}
        self._lock = RLock()

    def create_once(self, record: NotificationRecord) -> NotificationRecord:
        with self._lock:
            return self._records.setdefault(record.notification_id, record)

    def list(
        self, owner_id: CitizenID, limit: int, offset: int
    ) -> tuple[tuple[NotificationRecord, ...], int]:
        with self._lock:
            records = [item for item in self._records.values() if item.owner_id == owner_id]
        records.sort(key=lambda item: (item.created_at, item.notification_id), reverse=True)
        return tuple(records[offset : offset + limit]), len(records)

    def unread_count(self, owner_id: CitizenID) -> int:
        with self._lock:
            return sum(
                item.owner_id == owner_id and not item.is_read for item in self._records.values()
            )

    def mark_read(self, owner_id: CitizenID, notification_id: str) -> NotificationRecord:
        with self._lock:
            item = self._records.get(notification_id)
            if item is None or item.owner_id != owner_id:
                raise ResourceNotFoundError()
            if item.is_read:
                return item
            updated = item.model_copy(update={"is_read": True, "read_at": datetime.now(UTC)})
            self._records[notification_id] = updated
            return updated

    def get_preferences(self, owner_id: CitizenID) -> NotificationPreferences | None:
        with self._lock:
            return self._preferences.get(owner_id)

    def update_preferences(
        self,
        owner_id: CitizenID,
        *,
        expected_version: int,
        in_app_enabled: bool,
        application_updates: bool,
    ) -> NotificationPreferences:
        with self._lock:
            current = self._preferences.get(owner_id)
            current_version = current.version if current else 1
            if expected_version != current_version:
                raise ResourceConflictError()
            updated = NotificationPreferences(
                owner_id=owner_id,
                in_app_enabled=in_app_enabled,
                application_updates=application_updates,
                version=current_version + 1,
                updated_at=datetime.now(UTC),
            )
            self._preferences[owner_id] = updated
            return updated
