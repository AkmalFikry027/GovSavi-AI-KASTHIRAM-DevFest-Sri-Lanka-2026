"""Life Navigator API request and response schemas."""

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.life_navigator.models import LifeEvent, LifeEventCategory
from app.modules.privacy.ai_input import inspect_ai_question
from app.shared.schemas.domain import SupportedLanguage


class LifeNavigatorBaseSchema(BaseModel):
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)


class LifeNavigatorRequest(LifeNavigatorBaseSchema):
    query: str = Field(..., min_length=2, max_length=100, repr=False)
    lang: SupportedLanguage = SupportedLanguage.ENGLISH

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        decision = inspect_ai_question(value, maximum_length=100)
        if not decision.allowed or len(decision.normalized_question or "") < 2:
            raise ValueError("Please ask a general service question without personal details.")
        return decision.normalized_question or ""


class LifeNavigatorServiceRecommendation(LifeNavigatorBaseSchema):
    service_id: str
    title: str
    description: str
    department_id: str
    verification_status: str
    is_demo: bool
    required_document_ids: tuple[str, ...]
    application_step_count: int = Field(ge=0)


class LifeEventResponse(LifeNavigatorBaseSchema):
    event_id: str
    category: LifeEventCategory
    title: str
    description: str
    recommended_service_ids: tuple[str, ...]
    selected_language: SupportedLanguage
    fallback_applied: bool

    @classmethod
    def from_domain(
        cls,
        event: LifeEvent,
        language: SupportedLanguage,
        fallback_applied: bool = False,
    ) -> "LifeEventResponse":
        if language is SupportedLanguage.SINHALA:
            title, description = event.title_si, event.description_si
        elif language is SupportedLanguage.TAMIL:
            title, description = event.title_ta, event.description_ta
        else:
            title, description = event.title_en, event.description_en
        return cls(
            event_id=event.event_id,
            category=event.category,
            title=title,
            description=description,
            recommended_service_ids=event.service_ids,
            selected_language=language,
            fallback_applied=fallback_applied,
        )


class LifeEventListResponse(LifeNavigatorBaseSchema):
    items: tuple[LifeEventResponse, ...]
    total: int = Field(ge=0)
    selected_language: SupportedLanguage
    fallback_applied: bool


class LifeNavigatorDetectionResponse(LifeNavigatorBaseSchema):
    query: str
    items: tuple[LifeEventResponse, ...]
    recommended_services: tuple[LifeNavigatorServiceRecommendation, ...]
    selected_language: SupportedLanguage
    fallback_applied: bool
    disclaimer: str
