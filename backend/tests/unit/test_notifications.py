"""Tests for notification privacy, localization, deduplication and preferences."""

from uuid import uuid4

import pytest

from app.core.exceptions import ResourceConflictError, ResourceNotFoundError
from app.modules.notifications.models import (
    NotificationKind,
    NotificationPreferencesUpdate,
)
from app.modules.notifications.repository import InMemoryNotificationRepository
from app.modules.notifications.service import NotificationService
from app.shared.schemas.domain import SupportedLanguage


def test_notification_events_are_deduplicated_localized_and_privacy_minimized():
    owner = uuid4()
    repository = InMemoryNotificationRepository()
    service = NotificationService(repository)

    first = service.publish_once(
        owner,
        "draft:opaque-id:submission:receipt-id",
        NotificationKind.SUBMISSION_RECEIVED,
        SupportedLanguage.ENGLISH,
    )
    replay = service.publish_once(
        owner,
        "draft:opaque-id:submission:receipt-id",
        NotificationKind.SUBMISSION_RECEIVED,
        SupportedLanguage.ENGLISH,
    )
    assert first is not None and replay is not None
    assert first.notification_id == replay.notification_id
    assert "not a government submission" in first.messages[SupportedLanguage.ENGLISH].lower()
    assert "draft_id" not in first.model_dump()
    assert "owner_id" not in repr(first)

    localized = service.list(
        owner,
        language=SupportedLanguage.TAMIL,
    )
    assert len(localized.items) == 1
    assert localized.items[0].language is SupportedLanguage.TAMIL
    assert localized.unread_count == 1

    marked = service.mark_read(owner, first.notification_id)
    replayed_read = service.mark_read(owner, first.notification_id)
    assert marked.is_read is True
    assert marked.read_at == replayed_read.read_at
    assert service.list(owner, language=SupportedLanguage.ENGLISH).unread_count == 0
    with pytest.raises(ResourceNotFoundError):
        service.mark_read(uuid4(), first.notification_id)


def test_notification_preferences_are_versioned_and_stop_lifecycle_creation():
    owner = uuid4()
    service = NotificationService(InMemoryNotificationRepository())
    initial = service.get_preferences(owner)
    assert initial.in_app_enabled is True
    updated = service.update_preferences(
        owner,
        NotificationPreferencesUpdate(
            expected_version=initial.version,
            in_app_enabled=True,
            application_updates=False,
        ),
    )
    assert updated.version == initial.version + 1
    with pytest.raises(ResourceConflictError):
        service.update_preferences(
            owner,
            NotificationPreferencesUpdate(
                expected_version=initial.version,
                in_app_enabled=True,
                application_updates=True,
            ),
        )
    suppressed = service.publish_once(
        owner,
        "draft:another-id:updated:4",
        NotificationKind.DRAFT_UPDATED,
        SupportedLanguage.SINHALA,
    )
    assert suppressed is None
    assert service.list(owner, language=SupportedLanguage.SINHALA).items == ()
