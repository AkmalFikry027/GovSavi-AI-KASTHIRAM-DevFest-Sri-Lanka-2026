"""Life-event detection and catalogue-backed recommendations."""

import unicodedata

from app.core.exceptions.exceptions import InvalidRequestError
from app.modules.catalog.repository import CatalogRepository
from app.modules.life_navigator.models import LifeEvent, LifeEventCategory
from app.modules.life_navigator.schemas import (
    LifeEventListResponse,
    LifeEventResponse,
    LifeNavigatorDetectionResponse,
    LifeNavigatorServiceRecommendation,
)
from app.modules.privacy.ai_input import inspect_ai_question
from app.shared.schemas.domain import SupportedLanguage

DISCLAIMER = (
    "This is a synthetic GovSavi demonstration. Recommendations are informational "
    "only and do not determine eligibility or government approval."
)
_DISCLAIMERS = {
    SupportedLanguage.ENGLISH: DISCLAIMER,
    SupportedLanguage.SINHALA: (
        "මෙය ආදර්ශ තොරතුරු මඟපෙන්වීමක් පමණි. නිර්දේශ මඟින් නිල සුදුසුකම් තීරණය කිරීම හෝ අයදුම්පත් ඉදිරිපත් කිරීම සිදු නොවේ."
    ),
    SupportedLanguage.TAMIL: (
        "இது மாதிரி தகவல் வழிகாட்டுதல் மட்டுமே. பரிந்துரைகள் அதிகாரப்பூர்வ தகுதியைத் "
        "தீர்மானிக்காது அல்லது விண்ணப்பத்தை சமர்ப்பிக்காது."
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
                keywords_en=("birth", "baby", "newborn", "certificate"),
                keywords_si=("උපත", "උප්පැන්න", "ළදරු", "ශিশු"),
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
                keywords_si=("ගමන් බලපත්‍ර", "විදේශ", "සංචාර", "අන්තර්ජාතික ගමන්"),
                keywords_ta=("கடவுச்சீட்டு", "பயணம்", "வெளிநாடு"),
                service_ids=("srv_passport_ordinary", "srv_nic_application"),
            ),
            LifeEvent(
                event_id="retirement",
                category=LifeEventCategory.SOCIAL_WELFARE,
                title_en="Retirement",
                title_si="විශ්රාම ගැනීම",
                title_ta="ஓய்வு",
                description_en=(
                    "Explore civil-service retirement pension guidance. Confirm scheme rules "
                    "with the Department of Pensions and the employing authority."
                ),
                description_si="පಿಂචි සහ විශ්රාම සම්බන්ධ රාජ්‍ය සේවා සොයන්න.",
                description_ta="ஓய்வூதியம் மற்றும் ஓய்வுக்கு தொடர்பான பொதுச் சேவைகளைக் கண்டறியுங்கள்.",
                keywords_en=("pension", "retirement", "retired", "senior"),
                keywords_si=("විශ්රාම", "විශ්‍රාම", "පැන්ෂන්"),
                keywords_ta=("ஓய்வூதியம்", "ஓய்வு", "முதியவர்"),
                service_ids=("srv_senior_pension",),
            ),
        )

    @staticmethod
    def _language(language: SupportedLanguage) -> SupportedLanguage:
        if language in {
            SupportedLanguage.ENGLISH,
            SupportedLanguage.SINHALA,
            SupportedLanguage.TAMIL,
        }:
            return language
        return SupportedLanguage.ENGLISH

    async def _resolve_event(
        self,
        event: LifeEvent,
        language: SupportedLanguage,
    ) -> LifeEventResponse:
        published_ids = []
        for service_id in event.service_ids:
            service = await self._catalogue.get_service(service_id)
            if service is not None and service.is_published:
                published_ids.append(service_id)
        return LifeEventResponse.from_domain(
            event.model_copy(update={"service_ids": tuple(published_ids)}), language
        )

    async def list_events(self, lang: SupportedLanguage) -> LifeEventListResponse:
        language = self._language(lang)
        items = tuple([await self._resolve_event(event, language) for event in self._events])
        return LifeEventListResponse(
            items=items,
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
        return None if event is None else await self._resolve_event(event, language)

    async def detect(
        self,
        query: str,
        lang: SupportedLanguage,
    ) -> LifeNavigatorDetectionResponse:
        language = self._language(lang)
        privacy = inspect_ai_question(query, maximum_length=100, language=language)
        if not privacy.allowed or len(privacy.normalized_question or "") < 2:
            raise InvalidRequestError()
        query = privacy.normalized_question or ""
        normalized = query.casefold()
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
            score = sum(1 for keyword in keywords if _contains_phrase(normalized, keyword))
            if score:
                matches.append((score, event))

        matches.sort(key=lambda item: (-item[0], item[1].event_id))
        events = tuple([await self._resolve_event(event, language) for _, event in matches])

        recommended: list[LifeNavigatorServiceRecommendation] = []
        fallback_applied = False
        seen: set[str] = set()
        for _, event in matches:
            for service_id in event.service_ids:
                if service_id in seen:
                    continue
                service = await self._catalogue.get_service(service_id)
                if service is None or not service.is_published:
                    continue
                title, title_fallback = service.title.localize(language)
                description, description_fallback = service.description.localize(language)
                fallback_applied |= title_fallback or description_fallback
                recommended.append(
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
                seen.add(service_id)

        return LifeNavigatorDetectionResponse(
            query=query,
            items=events,
            recommended_services=tuple(recommended),
            selected_language=language,
            fallback_applied=fallback_applied,
            disclaimer=_DISCLAIMERS[language],
        )


def _contains_phrase(text: str, phrase: str) -> bool:
    """Keep native-script combining marks within words when checking boundaries."""
    phrase = unicodedata.normalize("NFC", phrase).casefold()

    def word_character(character: str) -> bool:
        return character == "_" or unicodedata.category(character)[0] in "LMN"

    start = text.find(phrase)
    while start >= 0:
        end = start + len(phrase)
        if (start == 0 or not word_character(text[start - 1])) and (
            end == len(text) or not word_character(text[end])
        ):
            return True
        start = text.find(phrase, start + 1)
    return False
