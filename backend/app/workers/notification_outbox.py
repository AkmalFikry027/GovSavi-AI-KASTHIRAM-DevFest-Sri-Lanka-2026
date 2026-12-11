"""One-shot Cloud Run Job entry point for at-least-once notification delivery."""

import argparse
from datetime import UTC, datetime
from typing import NamedTuple

from app.core.config import get_settings
from app.core.exceptions import ServiceUnavailableError
from app.db.firestore import FirestoreClientProvider
from app.modules.notifications.firestore_outbox import (
    MAX_ATTEMPTS,
    FirestoreNotificationOutboxRepository,
)
from app.modules.notifications.firestore_repository import FirestoreNotificationRepository
from app.modules.notifications.outbox import NotificationOutboxRepository
from app.modules.notifications.service import NotificationService

LEASE_SECONDS = 120


class OutboxBatchResult(NamedTuple):
    selected: int
    delivered: int
    retried: int
    failed: int
    skipped: int


class NotificationOutboxWorker:
    def __init__(
        self,
        outbox: NotificationOutboxRepository,
        notifications: NotificationService,
        *,
        max_attempts: int = MAX_ATTEMPTS,
        lease_seconds: int = LEASE_SECONDS,
    ) -> None:
        self._outbox = outbox
        self._notifications = notifications
        self._max_attempts = max_attempts
        self._lease_seconds = lease_seconds

    def process_once(
        self, *, batch_size: int = 50, now: datetime | None = None
    ) -> OutboxBatchResult:
        occurred_at = now or datetime.now(UTC)
        events = self._outbox.due(now=occurred_at, limit=batch_size)
        delivered = 0
        retried = 0
        failed = 0
        skipped = 0
        for due_event in events:
            claimed = self._outbox.claim(
                due_event.event_id, now=occurred_at, lease_seconds=self._lease_seconds
            )
            if claimed is None or claimed.lease_id is None:
                skipped += 1
                continue
            try:
                self._notifications.publish_once(
                    claimed.owner_id,
                    claimed.event_key,
                    claimed.kind,
                    claimed.language,
                )
            except Exception as error:
                error_code = (
                    "notification_store_unavailable"
                    if isinstance(error, ServiceUnavailableError)
                    else "notification_delivery_failed"
                )
                if self._outbox.retry(
                    claimed.event_id,
                    claimed.lease_id,
                    now=occurred_at,
                    error_code=error_code,
                    max_attempts=self._max_attempts,
                ):
                    if claimed.attempts >= self._max_attempts:
                        failed += 1
                    else:
                        retried += 1
                else:
                    skipped += 1
                continue
            if self._outbox.complete(claimed.event_id, claimed.lease_id, now=occurred_at):
                delivered += 1
            else:
                skipped += 1
        return OutboxBatchResult(len(events), delivered, retried, failed, skipped)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", required=True)
    parser.add_argument("--batch-size", type=int, default=50)
    args = parser.parse_args()
    if not 1 <= args.batch_size <= 100:
        parser.error("--batch-size must be between 1 and 100")

    settings = get_settings()
    if settings.draft_storage_backend != "firestore":
        parser.error("notification outbox worker requires DRAFT_STORAGE_BACKEND=firestore")
    provider = FirestoreClientProvider(settings)
    try:
        worker = NotificationOutboxWorker(
            FirestoreNotificationOutboxRepository(provider),
            NotificationService(FirestoreNotificationRepository(provider)),
        )
        result = worker.process_once(batch_size=args.batch_size)
        # Counts only: never log owner IDs, draft IDs, event IDs, or notification content.
        print(
            "notification_outbox_batch "
            f"selected={result.selected} delivered={result.delivered} "
            f"retried={result.retried} failed={result.failed} skipped={result.skipped}"
        )
    finally:
        provider.close()


if __name__ == "__main__":
    main()
