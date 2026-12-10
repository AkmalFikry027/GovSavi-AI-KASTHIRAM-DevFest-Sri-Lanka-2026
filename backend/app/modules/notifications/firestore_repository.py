"""Firestore adapter for bounded citizen notifications and preferences."""

from datetime import UTC, datetime
from typing import Any, cast

from google.api_core import exceptions as db_errors
from google.cloud.firestore_v1.base_query import FieldFilter
from google.cloud.firestore_v1.transaction import transactional

from app.core.exceptions import (
    ResourceConflictError,
    ResourceNotFoundError,
    ServiceUnavailableError,
)
from app.db.firestore import FirestoreClientProvider
from app.modules.notifications.models import NotificationPreferences, NotificationRecord
from app.modules.notifications.repository import NotificationRepository
from app.shared.schemas.domain import CitizenID

NOTIFICATIONS_COLLECTION = "citizen_notifications"
PREFERENCES_COLLECTION = "citizen_notification_preferences"
MAX_NOTIFICATION_PAGE_SIZE = 100


class FirestoreNotificationRepository(NotificationRepository):
    def __init__(self, provider: FirestoreClientProvider) -> None:
        self._provider = provider

    def _client(self) -> Any:
        try:
            return self._provider.get_client()
        except Exception:
            raise ServiceUnavailableError() from None

    def create_once(self, record: NotificationRecord) -> NotificationRecord:
        try:
            reference = (
                self._client().collection(NOTIFICATIONS_COLLECTION).document(record.notification_id)
            )
            reference.create(record.model_dump(mode="json"))
            return record
        except db_errors.AlreadyExists:
            snapshot = (
                self._client()
                .collection(NOTIFICATIONS_COLLECTION)
                .document(record.notification_id)
                .get()
            )
            data = snapshot.to_dict() if snapshot.exists else None
            if data is None:
                raise ServiceUnavailableError() from None
            return NotificationRecord.model_validate(data)
        except ServiceUnavailableError:
            raise
        except Exception:
            raise ServiceUnavailableError() from None

    def list(
        self, owner_id: CitizenID, limit: int, offset: int
    ) -> tuple[tuple[NotificationRecord, ...], int]:
        safe_limit = min(max(limit, 1), MAX_NOTIFICATION_PAGE_SIZE)
        try:
            query = (
                self._client()
                .collection(NOTIFICATIONS_COLLECTION)
                .where(filter=FieldFilter("owner_id", "==", str(owner_id)))
            )
            snapshots = query.count(alias="total").get()
            total = int(snapshots[0][0].value) if snapshots and snapshots[0] else 0
            rows = (
                query.order_by("created_at", direction="DESCENDING")
                .offset(max(offset, 0))
                .limit(safe_limit)
                .stream()
            )
            records = tuple(NotificationRecord.model_validate(row.to_dict()) for row in rows)
            return records, total
        except Exception:
            raise ServiceUnavailableError() from None

    def unread_count(self, owner_id: CitizenID) -> int:
        try:
            query = (
                self._client()
                .collection(NOTIFICATIONS_COLLECTION)
                .where(filter=FieldFilter("owner_id", "==", str(owner_id)))
                .where(filter=FieldFilter("is_read", "==", False))
            )
            results = query.count(alias="unread").get()
            return int(results[0][0].value) if results and results[0] else 0
        except Exception:
            raise ServiceUnavailableError() from None

    def mark_read(self, owner_id: CitizenID, notification_id: str) -> NotificationRecord:
        try:
            client = self._client()
            reference = client.collection(NOTIFICATIONS_COLLECTION).document(notification_id)
            transaction = client.transaction()

            @transactional
            def apply(tx: Any) -> NotificationRecord:
                snapshot = reference.get(transaction=tx)
                data = snapshot.to_dict() if snapshot.exists else None
                if data is None or str(data.get("owner_id")) != str(owner_id):
                    raise ResourceNotFoundError()
                item = NotificationRecord.model_validate(data)
                if item.is_read:
                    return item
                updated = item.model_copy(update={"is_read": True, "read_at": datetime.now(UTC)})
                tx.set(reference, updated.model_dump(mode="json"))
                return updated

            return cast(NotificationRecord, apply(transaction))
        except ResourceNotFoundError:
            raise
        except Exception:
            raise ServiceUnavailableError() from None

    def get_preferences(self, owner_id: CitizenID) -> NotificationPreferences | None:
        try:
            reference = self._client().collection(PREFERENCES_COLLECTION).document(str(owner_id))
            snapshot = reference.get()
            data = snapshot.to_dict() if snapshot.exists else None
            return NotificationPreferences.model_validate(data) if data else None
        except Exception:
            raise ServiceUnavailableError() from None

    def update_preferences(
        self,
        owner_id: CitizenID,
        *,
        expected_version: int,
        in_app_enabled: bool,
        application_updates: bool,
    ) -> NotificationPreferences:
        try:
            client = self._client()
            reference = client.collection(PREFERENCES_COLLECTION).document(str(owner_id))
            transaction = client.transaction()

            @transactional
            def apply(tx: Any) -> NotificationPreferences:
                snapshot = reference.get(transaction=tx)
                data = snapshot.to_dict() if snapshot.exists else None
                current = NotificationPreferences.model_validate(data) if data else None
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
                tx.set(reference, updated.model_dump(mode="json"))
                return updated

            return cast(NotificationPreferences, apply(transaction))
        except ResourceConflictError:
            raise
        except Exception:
            raise ServiceUnavailableError() from None
