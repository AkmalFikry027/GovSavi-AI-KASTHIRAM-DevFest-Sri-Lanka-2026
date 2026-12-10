"""Life-event detection with recommendations resolved from the service catalogue."""

import re

from app.core.exceptions import InvalidRequestError, ServiceUnavailableError
from app.modules.catalog.models import GovernmentService
from app.modules.catalog.repository import CatalogRepository
from app.modules.life_navigator.models import LifeEvent, LifeEventCategory
from app.modules.life_navigator.schemas import (
    LifeEventListResponse,
    LifeEventResponse,
    LifeNavigatorDetectionResponse,
    LifeNavigatorServiceRecommendation,
)
from app.modules.privacy.life_event_input import safe_life_event_query
from app.shared.schemas.domain import SupportedLanguage

_DISCLAIMER = {
    SupportedLanguage.ENGLISH: (
        "This is a synthetic GovSavi demonstration. Recommendations are informational only "
        "and do not determine eligibility or government approval."
    ),
    SupportedLanguage.SINHALA: (
        "මෙය GovSavi කෘත්‍රිම නිරූපණයකි. නිර්දේශ තොරතුරු සඳහා පමණක් වන අතර සුදුසුකම් හෝ රාජ්‍ය අනුමැතිය තීරණය නොකරයි."
    ),
    SupportedLanguage.TAMIL: (
        "இது GovSavi செயற்கை விளக்கமாகும். பரிந்துரைகள் தகவலுக்காக மட்டுமே; தகுதி அல்லது அரசாங்க "
        "அங்கீகாரத்தைத் தீர்மானிக்காது."
    ),
}


class LifeNavigatorService:
    def __init__(self, repository: CatalogRepository) -> None:
        self._catalogue = repository
        self._events = self._demo_events()

    @staticmethod
    def _demo_events() -> tuple[LifeEvent, ...]:
        return (
            LifeEvent(
                event_id="new_birth",
                category=LifeEventCategory.CIVIL_REGISTRATION,
                title_en="A new birth",
                title_si="නව උපතක්",
                title_ta="புதிய பிறப்பு",
                description_en="Find civil-registration services related to a birth.",
                description_si="උපතක් සම්බන්ධ සිවිල් ලියාපදිංචි සේවා සොයන්න.",
                description_ta="பிறப்புக்கு தொடர்பான குடிமைப் பதிவுச் சேவைகளைக் கண்டறியுங்கள்.",
                keywords_en=("birth", "baby", "newborn", "birth certificate"),
                keywords_si=("උපත", "උප්පැන්න", "ළදරු", "ශිශු"),
                keywords_ta=("பிறப்பு", "குழந்தை", "சான்றிதழ்"),
                service_ids=("srv_birth_certificate_copy",),
            ),
            LifeEvent(
                event_id="international_travel",
                category=LifeEventCategory.IDENTITY_AND_TRAVEL,
                title_en="International travel",
                title_si="අන්තර්ජාතික ගමන්",
                title_ta="சர்வதேச பயணம்",
                description_en="Explore passport and identity services for international travel.",
                description_si="අන්තර්ජාතික ගමන් සඳහා විදේශ ගමන් බලපත්‍ර සහ අනන්‍යතා සේවා බලන්න.",
                description_ta="சர்வதேச பயணத்திற்கான கடவுச்சீட்டு மற்றும் அடையாளச் சேவைகளை ஆராயுங்கள்.",
                keywords_en=("passport", "travel", "abroad", "visa"),
                keywords_si=("ගමන් බලපත්‍ර", "විදේශ", "සංචාර"),
                keywords_ta=("கடவுச்சீட்டு", "பயணம்", "வெளிநாடு"),
                service_ids=("srv_passport_ordinary", "srv_nic_application"),
            ),
            LifeEvent(
                event_id="retirement",
                category=LifeEventCategory.SOCIAL_WELFARE,
                title_en="Retirement",
                title_si="විශ්‍රාම ගැනීම",
                title_ta="ஓய்வு",
                description_en="Find pension and retirement-related public services.",
                description_si="විශ්‍රාම වැටුප් සහ විශ්‍රාම සම්බන්ධ රාජ්‍ය සේවා සොයන්න.",
                description_ta="ஓய்வூதியம் மற்றும் ஓய்வுக்கு தொடர்பான பொதுச் சேவைகளைக் கண்டறியுங்கள்.",
                keywords_en=("pension", "retirement", "retired", "senior"),
                keywords_si=("විශ්‍රාම", "විශ්‍රාම වැටුප්", "ජ්‍යෙෂ්ඨ"),
                keywords_ta=("ஓய்வூதியம்", "ஓய்வு", "முதியவர்"),
                service_ids=("srv_senior_pension",),
            ),
        )

    @staticmethod
    def _language(language: SupportedLanguage) -> SupportedLanguage:
        return language if language in SupportedLanguage else SupportedLanguage.ENGLISH

    def _resolve_event(
        self,
        event: LifeEvent,
        language: SupportedLanguage,
        services: tuple[GovernmentService, ...],
    ) -> LifeEventResponse:
        return LifeEventResponse.from_domain(
            event,
            language,
            tuple(service.service_id for service in services),
        )

    async def _published_services_for(
        self,
        event: LifeEvent,
    ) -> tuple[GovernmentService, ...]:
        services: list[GovernmentService] = []
        for service_id in event.service_ids:
            try:
                service = await self._catalogue.get_service(service_id)
            except RuntimeError:
                raise ServiceUnavailableError() from None
            if service is not None and service.is_published:
                services.append(service)
        return tuple(services)

    async def list_events(self, lang: SupportedLanguage) -> LifeEventListResponse:
        language = self._language(lang)
        items: list[LifeEventResponse] = []
        for event in self._events:
            services = await self._published_services_for(event)
            items.append(self._resolve_event(event, language, services))
        return LifeEventListResponse(
            items=tuple(items),
            total=len(items),
            selected_language=language,
            fallback_applied=False,
        )

    async def get_event(
        self,
        event_id: str,
        lang: SupportedLanguage,
    ) -> LifeEventResponse | None:
        language = self._language(lang)
        event = next((item for item in self._events if item.event_id == event_id), None)
        if event is None:
            return None
        return self._resolve_event(event, language, await self._published_services_for(event))

    async def detect(
        self,
        query: str,
        lang: SupportedLanguage,
    ) -> LifeNavigatorDetectionResponse:
        language = self._language(lang)
        safe_query = safe_life_event_query(query, language)
        if safe_query is None:
            raise InvalidRequestError()
        query = safe_query
        matches: list[tuple[int, LifeEvent]] = []

        for event in self._events:
            keywords = (
                *event.keywords_en,
                *event.keywords_si,
                *event.keywords_ta,
                event.title_en,
                event.title_si,
                event.title_ta,
            )
            score = sum(1 for keyword in keywords if _contains_phrase(query, keyword))
            if score:
                matches.append((score, event))

        matches.sort(key=lambda item: (-item[0], item[1].event_id))
        events: list[LifeEventResponse] = []
        recommendations: list[LifeNavigatorServiceRecommendation] = []
        fallback_applied = False
        seen: set[str] = set()
        for _, event in matches:
            services = await self._published_services_for(event)
            events.append(self._resolve_event(event, language, services))
            for service in services:
                if service.service_id in seen:
                    continue
                title, title_fallback = service.title.localize(language)
                description, description_fallback = service.description.localize(language)
                fallback_applied = fallback_applied or title_fallback or description_fallback
                recommendations.append(
                    LifeNavigatorServiceRecommendation(
                        service_id=service.service_id,
                        title=title,
                        description=description,
                        department_id=service.department_id,
                        verification_status=service.source_metadata.verification_status.value,
                        is_demo=service.is_demo,
                        required_document_ids=tuple(
                            document.document_id for document in service.required_documents
                        ),
                        application_step_count=len(service.application_steps),
                    )
                )
                seen.add(service.service_id)

        return LifeNavigatorDetectionResponse(
            query=query,
            items=tuple(events),
            recommended_services=tuple(recommendations),
            selected_language=language,
            fallback_applied=fallback_applied,
            disclaimer=_DISCLAIMER[language],
        )


def _contains_phrase(query: str, keyword: str) -> bool:
    """Match complete words or phrases, avoiding accidental substring recommendations."""
    return re.search(rf"(?<!\w){re.escape(keyword)}(?!\w)", query, re.IGNORECASE) is not None
