"""Privacy-minimized notification outbox contracts and deterministic event creation."""

from datetime import UTC, datetime, timedelta
from enum import StrEnum
from hashlib import sha256
from uuid import uuid4

from pydantic import Field

from app.modules.notifications.models import NotificationKind
from app.shared.schemas.domain import CitizenID, DomainModel, SupportedLanguage, UTCTimestamp


class OutboxStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    DELIVERED = "delivered"
    FAILED = "failed"


class NotificationOutboxEvent(DomainModel):
    event_id: str
    owner_id: CitizenID = Field(repr=False)
    draft_id: str
    event_key: str = Field(repr=False)
    kind: NotificationKind
    language: SupportedLanguage
    created_at: UTCTimestamp
    status: OutboxStatus = OutboxStatus.PENDING
    attempts: int = Field(default=0, ge=0, le=10)
    next_attempt_at: UTCTimestamp
    lease_id: str | None = Field(default=None, repr=False)
    lease_until: UTCTimestamp | None = Field(default=None, repr=False)
    last_error_code: str | None = None
    delivered_at: UTCTimestamp | None = None
    expires_at: UTCTimestamp | None = None


def firestore_event_data(event: NotificationOutboxEvent) -> dict[str, object]:
    """Keep queryable timestamps native while storing UUID references as strings."""
    data = event.model_dump(mode="python")
    data["owner_id"] = str(event.owner_id)
    return data


def make_outbox_event(
    owner_id: CitizenID,
    draft_id: str,
    kind: NotificationKind,
    language: SupportedLanguage,
    version_key: str,
    *,
    now: datetime | None = None,
) -> NotificationOutboxEvent:
    """Build an idempotent event key from a lifecycle operation, never citizen content."""
    occurred_at = now or datetime.now(UTC)
    deleted_version = version_key.removeprefix("deleted:")
    event_key = {
        NotificationKind.DRAFT_CREATED: f"draft:{draft_id}:created:{version_key}",
        NotificationKind.DRAFT_UPDATED: f"draft:{draft_id}:updated:{version_key}",
        NotificationKind.DRAFT_DELETED: f"draft:{draft_id}:deleted:{deleted_version}",
        NotificationKind.DOCUMENTS_UPDATED: f"draft:{draft_id}:documents:{version_key}",
        NotificationKind.REVIEW_CONFIRMED: f"draft:{draft_id}:review:{version_key}",
        NotificationKind.SUBMISSION_RECEIVED: f"draft:{draft_id}:submission:{version_key}",
        NotificationKind.SUBMISSION_CANCELLED: f"draft:{draft_id}:cancelled:{version_key}",
    }[kind]
    event_id = sha256(f"{owner_id}:{event_key}".encode()).hexdigest()
    return NotificationOutboxEvent(
        event_id=event_id,
        owner_id=owner_id,
        draft_id=draft_id,
        event_key=event_key,
        kind=kind,
        language=language,
        created_at=occurred_at,
        next_attempt_at=occurred_at,
    )


class NotificationOutboxRepository:
    """Storage contract shared by local tests and Firestore worker deployments."""

    def enqueue(self, event: NotificationOutboxEvent) -> None:
        raise NotImplementedError

    def due(self, *, now: datetime, limit: int) -> tuple[NotificationOutboxEvent, ...]:
        raise NotImplementedError

    def claim(
        self, event_id: str, *, now: datetime, lease_seconds: int
    ) -> NotificationOutboxEvent | None:
        raise NotImplementedError

    def complete(self, event_id: str, lease_id: str, *, now: datetime) -> bool:
        raise NotImplementedError

    def retry(
        self,
        event_id: str,
        lease_id: str,
        *,
        now: datetime,
        error_code: str,
        max_attempts: int,
    ) -> bool:
        raise NotImplementedError


class InMemoryNotificationOutboxRepository(NotificationOutboxRepository):
    """Thread-safe process-local outbox for tests and non-production development."""

    def __init__(self) -> None:
        from threading import RLock

        self._events: dict[str, NotificationOutboxEvent] = {}
        self._lock = RLock()

    def enqueue(self, event: NotificationOutboxEvent) -> None:
        with self._lock:
            self._events.setdefault(event.event_id, event)

    def due(self, *, now: datetime, limit: int) -> tuple[NotificationOutboxEvent, ...]:
        safe_limit = min(max(limit, 1), 100)
        with self._lock:
            eligible = [
                event
                for event in self._events.values()
                if (event.status is OutboxStatus.PENDING and event.next_attempt_at <= now)
                or (
                    event.status is OutboxStatus.PROCESSING
                    and event.lease_until is not None
                    and event.lease_until <= now
                )
            ]
        eligible.sort(key=lambda event: (event.next_attempt_at, event.event_id))
        return tuple(eligible[:safe_limit])

    def claim(
        self, event_id: str, *, now: datetime, lease_seconds: int
    ) -> NotificationOutboxEvent | None:
        with self._lock:
            event = self._events.get(event_id)
            if event is None or event not in self.due(now=now, limit=100):
                return None
            claimed = event.model_copy(
                update={
                    "status": OutboxStatus.PROCESSING,
                    "attempts": min(event.attempts + 1, 10),
                    "lease_id": uuid4().hex,
                    "lease_until": now + timedelta(seconds=lease_seconds),
                }
            )
            self._events[event_id] = claimed
            return claimed

    def complete(self, event_id: str, lease_id: str, *, now: datetime) -> bool:
        with self._lock:
            event = self._events.get(event_id)
            if event is None or event.status is not OutboxStatus.PROCESSING:
                return False
            if event.lease_id != lease_id:
                return False
            self._events[event_id] = event.model_copy(
                update={
                    "status": OutboxStatus.DELIVERED,
                    "delivered_at": now,
                    "lease_id": None,
                    "lease_until": None,
                    "expires_at": now + timedelta(days=30),
                }
            )
            return True

    def retry(
        self,
        event_id: str,
        lease_id: str,
        *,
        now: datetime,
        error_code: str,
        max_attempts: int,
    ) -> bool:
        with self._lock:
            event = self._events.get(event_id)
            if event is None or event.status is not OutboxStatus.PROCESSING:
                return False
            if event.lease_id != lease_id:
                return False
            exhausted = event.attempts >= max_attempts
            delay = min(60 * (2 ** max(event.attempts - 1, 0)), 3600)
            self._events[event_id] = event.model_copy(
                update={
                    "status": OutboxStatus.FAILED if exhausted else OutboxStatus.PENDING,
                    "next_attempt_at": now + timedelta(seconds=delay),
                    "last_error_code": error_code,
                    "lease_id": None,
                    "lease_until": None,
                    "expires_at": now + timedelta(days=30) if exhausted else None,
                }
            )
            return True
