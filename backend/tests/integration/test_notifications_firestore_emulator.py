"""Firestore Emulator coverage for idempotent notification events."""

import os
from collections.abc import Generator
from typing import Any
from uuid import uuid4

import pytest

from app.core.config.settings import Settings
from app.db.firestore import FirestoreClientProvider
from app.modules.notifications.firestore_repository import (
    NOTIFICATIONS_COLLECTION,
    PREFERENCES_COLLECTION,
    FirestoreNotificationRepository,
)
from app.modules.notifications.models import NotificationKind, NotificationPreferencesUpdate
from app.modules.notifications.service import NotificationService
from app.shared.schemas.domain import SupportedLanguage

pytestmark = pytest.mark.integration
PROJECT_ID = "demo-govsavi-step11"
FIRESTORE_HOST = "127.0.0.1:18180"


@pytest.fixture
def notifications_emulator() -> Generator[tuple[NotificationService, Any, Any], None, None]:
    if os.environ.get("GOVSAVI_RUN_FIREBASE_EMULATOR_TESTS") != "1":
        pytest.skip("Run scripts/test_firebase_emulators.sh for Firestore Emulator coverage")
    if (
        os.environ.get("GOOGLE_CLOUD_PROJECT") != PROJECT_ID
        or os.environ.get("FIRESTORE_EMULATOR_HOST") != FIRESTORE_HOST
    ):
        pytest.fail("Notification emulator tests require the fixed demo project and localhost")
    settings = Settings(
        _env_file=None,
        app_env="testing",
        firebase_project_id=PROJECT_ID,
        google_cloud_project=PROJECT_ID,
        firestore_emulator_host=FIRESTORE_HOST,
    )
    provider = FirestoreClientProvider(settings)
    client = provider.get_client()
    owner = uuid4()
    try:
        yield NotificationService(FirestoreNotificationRepository(provider)), client, owner
    finally:
        for row in (
            client.collection(NOTIFICATIONS_COLLECTION).where("owner_id", "==", str(owner)).stream()
        ):
            row.reference.delete()
        client.collection(PREFERENCES_COLLECTION).document(str(owner)).delete()
        provider.close()


def test_firestore_notifications_deduplicate_localize_mark_read_and_save_preferences(
    notifications_emulator,
):
    service, _, owner = notifications_emulator
    event_key = f"draft:opaque:{uuid4().hex}:version:3"
    first = service.publish_once(
        owner,
        event_key,
        NotificationKind.REVIEW_CONFIRMED,
        SupportedLanguage.ENGLISH,
    )
    replay = service.publish_once(
        owner,
        event_key,
        NotificationKind.REVIEW_CONFIRMED,
        SupportedLanguage.ENGLISH,
    )

    assert first is not None and replay is not None
    assert first.notification_id == replay.notification_id
    listing = service.list(owner, language=SupportedLanguage.SINHALA)
    assert len(listing.items) == 1
    assert listing.items[0].title == "සමාලෝචනය තහවුරු විය"
    assert listing.unread_count == 1
    assert service.mark_read(owner, first.notification_id).is_read is True
    assert service.list(owner, language=SupportedLanguage.ENGLISH).unread_count == 0

    preferences = service.update_preferences(
        owner,
        NotificationPreferencesUpdate(
            expected_version=1,
            in_app_enabled=False,
            application_updates=False,
        ),
    )
    assert preferences.version == 2
    assert (
        service.publish_once(
            owner,
            f"draft:opaque:{uuid4().hex}:version:4",
            NotificationKind.DRAFT_UPDATED,
            SupportedLanguage.ENGLISH,
        )
        is None
    )
