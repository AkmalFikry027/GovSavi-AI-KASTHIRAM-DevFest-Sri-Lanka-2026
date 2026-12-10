"""Outbox idempotency, failure recovery, lease and bounded retry coverage."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.modules.notifications.models import NotificationKind
from app.modules.notifications.outbox import (
    InMemoryNotificationOutboxRepository,
    NotificationOutboxEvent,
    OutboxStatus,
    make_outbox_event,
)
from app.modules.notifications.repository import InMemoryNotificationRepository
from app.modules.notifications.service import NotificationService
from app.shared.schemas.domain import SupportedLanguage
from app.workers.notification_outbox import NotificationOutboxWorker


def _event(*, now: datetime | None = None) -> NotificationOutboxEvent:
    return make_outbox_event(
        uuid4(),
        "synthetic-draft-01",
        NotificationKind.DRAFT_UPDATED,
        SupportedLanguage.ENGLISH,
        "4",
        now=now or datetime(2026, 12, 11, tzinfo=UTC),
    )


def test_outbox_events_are_deterministic_and_only_keep_minimal_references():
    owner = uuid4()
    kwargs = {
        "owner_id": owner,
        "draft_id": "synthetic-draft-01",
        "kind": NotificationKind.DRAFT_UPDATED,
        "language": SupportedLanguage.ENGLISH,
        "version_key": "4",
        "now": datetime(2026, 12, 11, tzinfo=UTC),
    }
    first = make_outbox_event(**kwargs)
    replay = make_outbox_event(**kwargs)

    assert first.event_id == replay.event_id
    assert first.event_key == "draft:synthetic-draft-01:updated:4"
    assert set(first.model_dump()) >= {
        "event_id",
        "owner_id",
        "draft_id",
        "kind",
        "language",
        "status",
        "attempts",
    }
    assert "answers" not in first.model_dump()
    assert "owner_id" not in repr(first)


def test_worker_retries_delivery_failure_and_recovers_after_restart():
    now = datetime(2026, 12, 11, tzinfo=UTC)
    outbox = InMemoryNotificationOutboxRepository()
    notification_repository = InMemoryNotificationRepository()
    service = NotificationService(notification_repository)
    event = _event(now=now)
    outbox.enqueue(event)

    class FailOnce:
        failed = False

        def publish_once(self, *args, **kwargs):
            if not self.failed:
                self.failed = True
                raise RuntimeError("raw failure details stay out of the event")
            return service.publish_once(*args, **kwargs)

    publisher = FailOnce()
    first_run = NotificationOutboxWorker(outbox, publisher).process_once(now=now)
    assert first_run.retried == 1
    assert first_run.failed == 0
    assert first_run.delivered == 0
    failed = outbox.due(now=now + timedelta(seconds=59), limit=10)
    assert failed == ()

    recovered = NotificationOutboxWorker(outbox, publisher).process_once(
        now=now + timedelta(seconds=60)
    )
    assert recovered.delivered == 1
    assert len(service.list(event.owner_id, language=event.language).items) == 1
    replay = NotificationOutboxWorker(outbox, service).process_once(now=now + timedelta(days=1))
    assert replay.selected == 0
    assert len(service.list(event.owner_id, language=event.language).items) == 1


def test_worker_claim_is_exclusive_across_concurrent_processes():
    now = datetime(2026, 12, 11, tzinfo=UTC)
    outbox = InMemoryNotificationOutboxRepository()
    event = _event(now=now)
    outbox.enqueue(event)

    def claim():
        return outbox.claim(event.event_id, now=now, lease_seconds=30)

    with ThreadPoolExecutor(max_workers=2) as pool:
        claims = tuple(pool.map(lambda _index: claim(), range(2)))
    assert sum(claim is not None for claim in claims) == 1


def test_expired_lease_recovers_and_retry_exhaustion_is_terminal():
    now = datetime(2026, 12, 11, tzinfo=UTC)
    outbox = InMemoryNotificationOutboxRepository()
    event = _event(now=now)
    outbox.enqueue(event)
    claimed = outbox.claim(event.event_id, now=now, lease_seconds=5)
    assert claimed is not None and claimed.lease_id is not None

    recovered = outbox.claim(event.event_id, now=now + timedelta(seconds=5), lease_seconds=5)
    assert recovered is not None and recovered.lease_id != claimed.lease_id
    assert not outbox.complete(event.event_id, claimed.lease_id, now=now)

    assert outbox.retry(
        event.event_id,
        recovered.lease_id,
        now=now + timedelta(seconds=5),
        error_code="notification_store_unavailable",
        max_attempts=3,
    )
    second = outbox.claim(event.event_id, now=now + timedelta(seconds=125), lease_seconds=5)
    assert second is not None and second.lease_id is not None
    assert outbox.retry(
        event.event_id,
        second.lease_id,
        now=now + timedelta(seconds=125),
        error_code="notification_store_unavailable",
        max_attempts=3,
    )
    assert outbox.due(now=now + timedelta(days=2), limit=10) == ()
    snapshot = outbox._events[event.event_id]
    assert snapshot.status is OutboxStatus.FAILED
    assert snapshot.last_error_code == "notification_store_unavailable"


def test_worker_reports_terminal_delivery_failure_without_sensitive_details():
    now = datetime(2026, 12, 11, tzinfo=UTC)
    outbox = InMemoryNotificationOutboxRepository()
    event = _event(now=now)
    outbox.enqueue(event)

    class AlwaysFails:
        def publish_once(self, *_args, **_kwargs):
            raise RuntimeError("synthetic private details")

    worker = NotificationOutboxWorker(outbox, AlwaysFails(), max_attempts=1)
    result = worker.process_once(now=now)

    assert result.failed == 1
    assert result.retried == 0
    assert outbox._events[event.event_id].status is OutboxStatus.FAILED
    assert outbox._events[event.event_id].last_error_code == "notification_delivery_failed"


def test_publication_before_worker_interruption_does_not_duplicate_notification():
    now = datetime(2026, 12, 11, tzinfo=UTC)

    class LoseFirstCompletion(InMemoryNotificationOutboxRepository):
        interrupted = False

        def complete(self, event_id, lease_id, *, now):
            if not self.interrupted:
                self.interrupted = True
                return False
            return super().complete(event_id, lease_id, now=now)

    outbox = LoseFirstCompletion()
    notifications = NotificationService(InMemoryNotificationRepository())
    event = _event(now=now)
    outbox.enqueue(event)

    interrupted = NotificationOutboxWorker(outbox, notifications).process_once(now=now)
    assert interrupted.delivered == 0
    first_count = len(notifications.list(event.owner_id, language=event.language).items)
    assert first_count == 1

    resumed = NotificationOutboxWorker(outbox, notifications).process_once(
        now=now + timedelta(seconds=121)
    )
    assert resumed.delivered == 1
    assert len(notifications.list(event.owner_id, language=event.language).items) == 1
