"""Bounded, multilingual request and response contracts for Life Navigator."""

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.life_navigator.models import LifeEvent, LifeEventCategory
from app.modules.privacy.life_event_input import safe_life_event_query
from app.shared.schemas.domain import SupportedLanguage


class LifeNavigatorBaseSchema(BaseModel):
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)


class LifeNavigatorRequest(LifeNavigatorBaseSchema):
    query: str = Field(strict=True, min_length=2, max_length=100, repr=False)
    lang: SupportedLanguage = SupportedLanguage.ENGLISH

    @field_validator("query")
    @classmethod
    def protect_query(cls, value: str) -> str:
        normalized = safe_life_event_query(value)
        if normalized is None:
            raise ValueError("Please describe a service without private details.")
        return normalized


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
    record_version: int = Field(ge=1)
    is_demo: bool
    provenance: str

    @classmethod
    def from_domain(
        cls,
        event: LifeEvent,
        language: SupportedLanguage,
        recommended_service_ids: tuple[str, ...] | None = None,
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
            recommended_service_ids=(
                event.service_ids if recommended_service_ids is None else recommended_service_ids
            ),
            selected_language=language,
            fallback_applied=False,
            record_version=event.record_version,
            is_demo=event.is_demo,
            provenance=event.provenance,
        )


class LifeEventListResponse(LifeNavigatorBaseSchema):
    items: tuple[LifeEventResponse, ...]
    total: int = Field(ge=0)
    selected_language: SupportedLanguage
    fallback_applied: bool


class LifeNavigatorDetectionResponse(LifeNavigatorBaseSchema):
    query: str = Field(repr=False)
    items: tuple[LifeEventResponse, ...]
    recommended_services: tuple[LifeNavigatorServiceRecommendation, ...]
    selected_language: SupportedLanguage
    fallback_applied: bool
    disclaimer: str
