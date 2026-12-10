"""Notification lifecycle orchestration with localized generic messages."""

from datetime import UTC, datetime
from hashlib import sha256

from app.core.exceptions import ResourceNotFoundError
from app.modules.notifications.models import (
    NotificationKind,
    NotificationListResponse,
    NotificationPreferences,
    NotificationPreferencesResponse,
    NotificationPreferencesUpdate,
    NotificationReadResponse,
    NotificationRecord,
    localized_notification,
)
from app.modules.notifications.repository import NotificationRepository
from app.shared.schemas.domain import CitizenID, SupportedLanguage

_TEXT = {
    NotificationKind.DRAFT_CREATED: (
        ("Draft saved", "කෙටුම්පත සුරැකිණි", "வரைவு சேமிக்கப்பட்டது"),
        (
            "Your demonstration application draft was saved.",
            "ඔබගේ නිරූපණ අයදුම් කෙටුම්පත සුරැකිණි.",
            "உங்கள் விளக்க விண்ணப்ப வரைவு சேமிக்கப்பட்டது.",
        ),
    ),
    NotificationKind.DRAFT_UPDATED: (
        ("Draft updated", "කෙටුම්පත යාවත්කාලීන විය", "வரைவு புதுப்பிக்கப்பட்டது"),
        (
            "Your demonstration application draft was updated.",
            "ඔබගේ නිරූපණ අයදුම් කෙටුම්පත යාවත්කාලීන විය.",
            "உங்கள் விளக்க விண்ணப்ப வரைவு புதுப்பிக்கப்பட்டது.",
        ),
    ),
    NotificationKind.DRAFT_DELETED: (
        ("Draft removed", "කෙටුම්පත ඉවත් කරන ලදී", "வரைவு நீக்கப்பட்டது"),
        (
            "A demonstration application draft was removed.",
            "නිරූපණ අයදුම් කෙටුම්පතක් ඉවත් කරන ලදී.",
            "விளக்க விண்ணப்ப வரைவு ஒன்று நீக்கப்பட்டது.",
        ),
    ),
    NotificationKind.DOCUMENTS_UPDATED: (
        ("Checklist updated", "ලේඛන ලැයිස්තුව යාවත්කාලීන විය", "ஆவணப் பட்டியல் புதுப்பிக்கப்பட்டது"),
        (
            "A demonstration application checklist was updated.",
            "නිරූපණ අයදුම් ලේඛන ලැයිස්තුවක් යාවත්කාලීන විය.",
            "விளக்க விண்ணப்ப ஆவணப் பட்டியல் புதுப்பிக்கப்பட்டது.",
        ),
    ),
    NotificationKind.REVIEW_CONFIRMED: (
        ("Review confirmed", "සමාලෝචනය තහවුරු විය", "மதிப்பாய்வு உறுதிப்படுத்தப்பட்டது"),
        (
            "You confirmed a complete demonstration application review.",
            "ඔබ සම්පූර්ණ නිරූපණ අයදුම් සමාලෝචනයක් තහවුරු කළා.",
            "முழுமையான விளக்க விண்ணப்ப மதிப்பாய்வை உறுதிப்படுத்தினீர்கள்.",
        ),
    ),
    NotificationKind.SUBMISSION_RECEIVED: (
        ("Demonstration submitted", "නිරූපණය ඉදිරිපත් විය", "விளக்கம் சமர்ப்பிக்கப்பட்டது"),
        (
            "Your demonstration application was recorded. This is not a government submission.",
            "ඔබගේ නිරූපණ අයදුම සටහන් විය. මෙය රජයේ ඉදිරිපත් කිරීමක් නොවේ.",
            "உங்கள் விளக்க விண்ணப்பம் பதிவு செய்யப்பட்டது. இது அரசாங்க சமர்ப்பிப்பு அல்ல.",
        ),
    ),
    NotificationKind.SUBMISSION_CANCELLED: (
        ("Demonstration cancelled", "නිරූපණය අවලංගු විය", "விளக்கம் ரத்து செய்யப்பட்டது"),
        (
            "A demonstration application was cancelled.",
            "නිරූපණ අයදුමක් අවලංගු කරන ලදී.",
            "விளக்க விண்ணப்பம் ரத்து செய்யப்பட்டது.",
        ),
    ),
}


class NotificationService:
    def __init__(self, repository: NotificationRepository) -> None:
        self._repository = repository

    def publish_once(
        self,
        owner_id: CitizenID,
        event_key: str,
        kind: NotificationKind,
        language: SupportedLanguage,
    ) -> NotificationRecord | None:
        preferences = self._get_preferences(owner_id)
        if not preferences.in_app_enabled or not preferences.application_updates:
            return None
        if len(event_key) > 200:
            raise ValueError("event key exceeds the bounded lifecycle-event limit")
        event_hash = sha256(f"{kind.value}:{event_key}".encode()).hexdigest()
        notification_id = sha256(f"{owner_id}:{event_hash}".encode("ascii")).hexdigest()
        titles, messages = _TEXT[kind]
        return self._repository.create_once(
            NotificationRecord(
                notification_id=notification_id,
                owner_id=owner_id,
                event_key_hash=event_hash,
                kind=kind,
                titles={
                    SupportedLanguage.ENGLISH: titles[0],
                    SupportedLanguage.SINHALA: titles[1],
                    SupportedLanguage.TAMIL: titles[2],
                },
                messages={
                    SupportedLanguage.ENGLISH: messages[0],
                    SupportedLanguage.SINHALA: messages[1],
                    SupportedLanguage.TAMIL: messages[2],
                },
                language=language,
                created_at=datetime.now(UTC),
            )
        )

    def list(
        self,
        owner_id: CitizenID,
        *,
        language: SupportedLanguage,
        limit: int = 20,
        offset: int = 0,
    ) -> NotificationListResponse:
        safe_limit = min(max(limit, 1), 100)
        safe_offset = max(offset, 0)
        items, _total = self._repository.list(owner_id, safe_limit, safe_offset)
        return NotificationListResponse(
            items=tuple(localized_notification(item, language) for item in items),
            limit=safe_limit,
            offset=safe_offset,
            unread_count=self._repository.unread_count(owner_id),
            selected_language=language,
        )

    def mark_read(self, owner_id: CitizenID, notification_id: str) -> NotificationReadResponse:
        item = self._repository.mark_read(owner_id, notification_id)
        if item.read_at is None:
            raise ResourceNotFoundError()
        return NotificationReadResponse(
            notification_id=item.notification_id,
            is_read=item.is_read,
            read_at=item.read_at,
        )

    def get_preferences(self, owner_id: CitizenID) -> NotificationPreferencesResponse:
        return self._preferences_response(self._get_preferences(owner_id))

    def _get_preferences(self, owner_id: CitizenID) -> NotificationPreferences:
        item = self._repository.get_preferences(owner_id)
        if item is not None:
            return item
        return NotificationPreferences(owner_id=owner_id, updated_at=datetime.now(UTC))

    def update_preferences(
        self,
        owner_id: CitizenID,
        payload: NotificationPreferencesUpdate,
    ) -> NotificationPreferencesResponse:
        item = self._repository.update_preferences(
            owner_id,
            expected_version=payload.expected_version,
            in_app_enabled=payload.in_app_enabled,
            application_updates=payload.application_updates,
        )
        return self._preferences_response(item)

    @staticmethod
    def _preferences_response(
        item: NotificationPreferences,
    ) -> NotificationPreferencesResponse:
        return NotificationPreferencesResponse(
            in_app_enabled=item.in_app_enabled,
            application_updates=item.application_updates,
            version=item.version,
            updated_at=item.updated_at,
        )
