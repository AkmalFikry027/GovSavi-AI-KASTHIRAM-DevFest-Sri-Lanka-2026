"""Firestore implementation of the notification outbox claim and retry protocol."""

from datetime import datetime, timedelta
from typing import Any, cast
from uuid import uuid4

from google.cloud.firestore_v1.base_query import FieldFilter
from google.cloud.firestore_v1.transaction import transactional

from app.core.exceptions import ServiceUnavailableError
from app.db.firestore import FirestoreClientProvider
from app.modules.notifications.outbox import (
    NotificationOutboxEvent,
    NotificationOutboxRepository,
    OutboxStatus,
    firestore_event_data,
)

COLLECTION = "notification_outbox"
MAX_BATCH_SIZE = 100
MAX_ATTEMPTS = 5
RETENTION_DAYS = 30


class FirestoreNotificationOutboxRepository(NotificationOutboxRepository):
    def __init__(self, provider: FirestoreClientProvider) -> None:
        self._provider = provider

    def _collection(self) -> Any:
        try:
            return self._provider.get_client().collection(COLLECTION)
        except Exception:
            raise ServiceUnavailableError() from None

    def enqueue(self, event: NotificationOutboxEvent) -> None:
        """Standalone enqueue is intended for administrative replay only.

        Application mutations enqueue through their own Firestore transaction.
        """
        try:
            self._collection().document(event.event_id).create(firestore_event_data(event))
        except Exception:
            raise ServiceUnavailableError() from None

    def due(self, *, now: datetime, limit: int) -> tuple[NotificationOutboxEvent, ...]:
        safe_limit = min(max(limit, 1), MAX_BATCH_SIZE)
        try:
            collection = self._collection()
            pending = (
                collection.where(filter=FieldFilter("status", "==", OutboxStatus.PENDING.value))
                .where(filter=FieldFilter("next_attempt_at", "<=", now))
                .order_by("next_attempt_at")
                .limit(safe_limit)
                .stream()
            )
            abandoned = (
                collection.where(filter=FieldFilter("status", "==", OutboxStatus.PROCESSING.value))
                .where(filter=FieldFilter("lease_until", "<=", now))
                .order_by("lease_until")
                .limit(safe_limit)
                .stream()
            )
            events = {
                row.id: NotificationOutboxEvent.model_validate(row.to_dict())
                for row in (*tuple(pending), *tuple(abandoned))
            }
            return tuple(
                sorted(
                    events.values(),
                    key=lambda event: (event.next_attempt_at, event.event_id),
                )[:safe_limit]
            )
        except Exception:
            raise ServiceUnavailableError() from None

    def claim(
        self, event_id: str, *, now: datetime, lease_seconds: int
    ) -> NotificationOutboxEvent | None:
        try:
            client = self._provider.get_client()
            reference = client.collection(COLLECTION).document(event_id)
            transaction = client.transaction()

            @transactional
            def apply(tx: Any) -> NotificationOutboxEvent | None:
                snapshot = reference.get(transaction=tx)
                data = snapshot.to_dict() if snapshot.exists else None
                if data is None:
                    return None
                event = NotificationOutboxEvent.model_validate(data)
                is_pending = event.status is OutboxStatus.PENDING and event.next_attempt_at <= now
                lease_expired = (
                    event.status is OutboxStatus.PROCESSING
                    and event.lease_until is not None
                    and event.lease_until <= now
                )
                if not (is_pending or lease_expired):
                    return None
                claimed = event.model_copy(
                    update={
                        "status": OutboxStatus.PROCESSING,
                        "attempts": min(event.attempts + 1, 10),
                        "lease_id": uuid4().hex,
                        "lease_until": now + timedelta(seconds=lease_seconds),
                    }
                )
                tx.set(reference, firestore_event_data(claimed))
                return claimed

            return cast(NotificationOutboxEvent | None, apply(transaction))
        except Exception:
            raise ServiceUnavailableError() from None

    def complete(self, event_id: str, lease_id: str, *, now: datetime) -> bool:
        return self._finish(event_id, lease_id, now=now, delivered=True)

    def retry(
        self,
        event_id: str,
        lease_id: str,
        *,
        now: datetime,
        error_code: str,
        max_attempts: int,
    ) -> bool:
        return self._finish(
            event_id,
            lease_id,
            now=now,
            delivered=False,
            error_code=error_code,
            max_attempts=max_attempts,
        )

    def _finish(
        self,
        event_id: str,
        lease_id: str,
        *,
        now: datetime,
        delivered: bool,
        error_code: str | None = None,
        max_attempts: int = MAX_ATTEMPTS,
    ) -> bool:
        try:
            client = self._provider.get_client()
            reference = client.collection(COLLECTION).document(event_id)
            transaction = client.transaction()

            @transactional
            def apply(tx: Any) -> bool:
                snapshot = reference.get(transaction=tx)
                data = snapshot.to_dict() if snapshot.exists else None
                if data is None:
                    return False
                event = NotificationOutboxEvent.model_validate(data)
                if event.status is not OutboxStatus.PROCESSING or event.lease_id != lease_id:
                    return False
                if delivered:
                    updated = event.model_copy(
                        update={
                            "status": OutboxStatus.DELIVERED,
                            "delivered_at": now,
                            "expires_at": now + timedelta(days=RETENTION_DAYS),
                            "lease_id": None,
                            "lease_until": None,
                        }
                    )
                else:
                    exhausted = event.attempts >= max_attempts
                    delay_seconds = min(60 * (2 ** max(event.attempts - 1, 0)), 3600)
                    updated = event.model_copy(
                        update={
                            "status": OutboxStatus.FAILED if exhausted else OutboxStatus.PENDING,
                            "next_attempt_at": now + timedelta(seconds=delay_seconds),
                            "last_error_code": error_code,
                            "expires_at": now + timedelta(days=RETENTION_DAYS)
                            if exhausted
                            else None,
                            "lease_id": None,
                            "lease_until": None,
                        }
                    )
                tx.set(reference, firestore_event_data(updated))
                return True

            return bool(apply(transaction))
        except Exception:
            raise ServiceUnavailableError() from None
