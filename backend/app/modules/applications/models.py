"""Citizen-owned application drafts and privacy-safe lifecycle activity."""

from enum import StrEnum
from typing import Annotated

from pydantic import Field, StringConstraints

from app.modules.forms.models import FormScalar
from app.shared.schemas.domain import (
    CitizenID,
    DomainModel,
    PositiveVersion,
    SupportedLanguage,
    UTCTimestamp,
)


class DraftStatus(StrEnum):
    DRAFT = "draft"
    IN_PROGRESS = "in_progress"


class DraftActivityType(StrEnum):
    CREATED = "created"
    UPDATED = "updated"
    DELETED = "deleted"


class DraftActivityEvent(DomainModel):
    event_id: str
    activity_type: DraftActivityType
    version: int = Field(ge=1)
    occurred_at: UTCTimestamp


class ApplicationDraft(DomainModel):
    draft_id: str
    owner_id: CitizenID = Field(repr=False)
    template_id: str
    template_version: PositiveVersion
    language: SupportedLanguage
    answers: dict[str, FormScalar] = Field(max_length=100, repr=False)
    status: DraftStatus = DraftStatus.DRAFT
    version: PositiveVersion = 1
    activity: tuple[DraftActivityEvent, ...] = Field(max_length=50)
    created_at: UTCTimestamp
    updated_at: UTCTimestamp


class DraftUpdate(DomainModel):
    expected_version: PositiveVersion
    answers: dict[str, FormScalar] = Field(max_length=100, repr=False)
    status: DraftStatus | None = None


DraftID = Annotated[
    str, StringConstraints(strict=True, min_length=1, max_length=80, pattern=r"^[A-Za-z0-9_-]+$")
]
