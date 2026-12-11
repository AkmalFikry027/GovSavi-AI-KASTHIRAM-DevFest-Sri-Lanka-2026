"""Localized, privacy-minimized in-app notification contracts."""

from enum import StrEnum

from pydantic import Field

from app.shared.schemas.domain import (
    CitizenID,
    DomainModel,
    PositiveVersion,
    SupportedLanguage,
    UTCTimestamp,
)


class NotificationKind(StrEnum):
    DRAFT_CREATED = "draft_created"
    DRAFT_UPDATED = "draft_updated"
    DRAFT_DELETED = "draft_deleted"
    DOCUMENTS_UPDATED = "documents_updated"
    REVIEW_CONFIRMED = "review_confirmed"
    SUBMISSION_RECEIVED = "submission_received"
    SUBMISSION_CANCELLED = "submission_cancelled"


class NotificationRecord(DomainModel):
    notification_id: str
    owner_id: CitizenID = Field(repr=False)
    event_key_hash: str = Field(repr=False)
    kind: NotificationKind
    titles: dict[SupportedLanguage, str]
    messages: dict[SupportedLanguage, str]
    language: SupportedLanguage
    created_at: UTCTimestamp
    read_at: UTCTimestamp | None = None
    is_read: bool = False
    is_demo: bool = True


class NotificationPreferences(DomainModel):
    owner_id: CitizenID = Field(repr=False)
    in_app_enabled: bool = True
    application_updates: bool = True
    version: PositiveVersion = 1
    updated_at: UTCTimestamp


class NotificationPreferencesUpdate(DomainModel):
    expected_version: PositiveVersion
    in_app_enabled: bool
    application_updates: bool


class NotificationResponse(DomainModel):
    notification_id: str
    kind: NotificationKind
    title: str
    message: str
    language: SupportedLanguage
    created_at: UTCTimestamp
    read_at: UTCTimestamp | None
    is_read: bool
    is_demo: bool = True


class NotificationListResponse(DomainModel):
    items: tuple[NotificationResponse, ...]
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)
    unread_count: int = Field(ge=0)
    selected_language: SupportedLanguage


class NotificationReadResponse(DomainModel):
    notification_id: str
    is_read: bool
    read_at: UTCTimestamp


class NotificationPreferencesResponse(DomainModel):
    in_app_enabled: bool
    application_updates: bool
    version: PositiveVersion
    updated_at: UTCTimestamp


def localized_notification(
    record: NotificationRecord,
    language: SupportedLanguage,
) -> NotificationResponse:
    return NotificationResponse(
        notification_id=record.notification_id,
        kind=record.kind,
        title=record.titles[language],
        message=record.messages[language],
        language=language,
        created_at=record.created_at,
        read_at=record.read_at,
        is_read=record.is_read,
        is_demo=True,
    )
