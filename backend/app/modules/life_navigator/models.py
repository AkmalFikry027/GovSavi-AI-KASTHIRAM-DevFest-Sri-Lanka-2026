"""Curated life-event labels and catalogue service references."""

from enum import StrEnum

from app.shared.schemas.domain import DomainModel


class LifeEventCategory(StrEnum):
    CIVIL_REGISTRATION = "civil_registration"
    IDENTITY_AND_TRAVEL = "identity_and_travel"
    SOCIAL_WELFARE = "social_welfare"


class LifeEvent(DomainModel):
    event_id: str
    category: LifeEventCategory
    title_en: str
    title_si: str
    title_ta: str
    description_en: str
    description_si: str
    description_ta: str
    keywords_en: tuple[str, ...]
    keywords_si: tuple[str, ...]
    keywords_ta: tuple[str, ...]
    service_ids: tuple[str, ...]
