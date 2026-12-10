"""Firestore Emulator tests for transactional outbox delivery recovery."""

import os
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from google.cloud.firestore_v1.base_query import FieldFilter

from app.core.config.settings import Settings
from app.db.firestore import FirestoreClientProvider
from app.modules.notifications.firestore_outbox import (
    COLLECTION,
    FirestoreNotificationOutboxRepository,
)
from app.modules.notifications.models import NotificationKind
from app.modules.notifications.outbox import make_outbox_event
from app.shared.schemas.domain import SupportedLanguage

pytestmark = pytest.mark.integration
PROJECT_ID = "demo-govsavi-step11"
FIRESTORE_HOST = "127.0.0.1:18180"


@pytest.fixture
def outbox_emulator() -> Generator[
    tuple[FirestoreNotificationOutboxRepository, Any, FirestoreClientProvider], None, None
]:
    if os.environ.get("GOVSAVI_RUN_FIREBASE_EMULATOR_TESTS") != "1":
        pytest.skip("Run scripts/test_firebase_emulators.sh for Firestore Emulator coverage")
    if (
        os.environ.get("GOOGLE_CLOUD_PROJECT") != PROJECT_ID
        or os.environ.get("FIRESTORE_EMULATOR_HOST") != FIRESTORE_HOST
    ):
        pytest.fail("Outbox emulator tests require the fixed demo project and localhost")
    settings = Settings(
        _env_file=None,
        app_env="testing",
        firebase_project_id=PROJECT_ID,
        google_cloud_project=PROJECT_ID,
        firestore_emulator_host=FIRESTORE_HOST,
    )
    provider = FirestoreClientProvider(settings)
    client = provider.get_client()
    repository = FirestoreNotificationOutboxRepository(provider)
    try:
        yield repository, client, provider
    finally:
        for row in (
            client.collection(COLLECTION)
            .where(filter=FieldFilter("event_key", "==", f"test-cleanup:{id(provider)}"))
            .stream()
        ):
            row.reference.delete()
        provider.close()


def test_outbox_claim_retry_and_completion_survive_repository_restart(outbox_emulator):
    repository, client, provider = outbox_emulator
    now = datetime.now(UTC)
    event_id = f"test-{uuid4().hex}"
    event = make_outbox_event(
        uuid4(),
        event_id,
        NotificationKind.DRAFT_UPDATED,
        SupportedLanguage.TAMIL,
        "3",
        now=now,
    ).model_copy(update={"event_id": event_id, "event_key": f"test-cleanup:{id(provider)}"})
    repository.enqueue(event)

    def claim_once(_index: int):
        return repository.claim(event_id, now=now, lease_seconds=15)

    with ThreadPoolExecutor(max_workers=2) as pool:
        claims = tuple(pool.map(claim_once, range(2)))
    claimed = next(item for item in claims if item is not None)
    assert sum(item is not None for item in claims) == 1
    assert claimed.lease_id is not None
    assert repository.retry(
        event_id,
        claimed.lease_id,
        now=now,
        error_code="notification_store_unavailable",
        max_attempts=2,
    )

    restarted = FirestoreNotificationOutboxRepository(provider)
    due_at = now + timedelta(seconds=60)
    assert [item.event_id for item in restarted.due(now=due_at, limit=5)] == [event_id]
    second_claim = restarted.claim(event_id, now=due_at, lease_seconds=15)
    assert second_claim is not None and second_claim.lease_id is not None
    assert restarted.complete(event_id, second_claim.lease_id, now=due_at)
    stored = client.collection(COLLECTION).document(event_id).get().to_dict()
    assert stored is not None
    assert stored["status"] == "delivered"
    assert stored["attempts"] == 2
    assert stored["last_error_code"] == "notification_store_unavailable"
