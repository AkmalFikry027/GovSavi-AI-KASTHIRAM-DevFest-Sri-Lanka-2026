"""Citizen-owned application drafts and privacy-safe lifecycle activity."""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from app.modules.documents.models import (
    DocumentChecklistStatus,
    SyntheticDocumentReference,
    SyntheticExtractionResult,
)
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
    SUBMITTED_SIMULATED = "submitted_simulated"


class DraftActivityType(StrEnum):
    CREATED = "created"
    UPDATED = "updated"
    DELETED = "deleted"
    DOCUMENT_UPDATED = "document_updated"
    REVIEW_CONFIRMED = "review_confirmed"
    SUBMITTED_SIMULATED = "submitted_simulated"


class DraftActivityEvent(DomainModel):
    event_id: str
    activity_type: DraftActivityType
    version: int = Field(ge=1)
    occurred_at: UTCTimestamp


class DraftDocumentProgress(DomainModel):
    document_id: str
    status: DocumentChecklistStatus = DocumentChecklistStatus.MISSING
    reference: SyntheticDocumentReference | None = None
    sample_extraction: SyntheticExtractionResult | None = None


class ReviewConfirmation(DomainModel):
    confirmation_id: str
    confirmed_version: PositiveVersion
    confirmed_catalogue_version: PositiveVersion
    confirmed_at: UTCTimestamp
    is_demo: Literal[True] = True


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
    document_progress: tuple[DraftDocumentProgress, ...] = Field(default=(), max_length=100)
    review_confirmation: ReviewConfirmation | None = None
    created_at: UTCTimestamp
    updated_at: UTCTimestamp


class DraftUpdate(DomainModel):
    expected_version: PositiveVersion
    answers: dict[str, FormScalar] = Field(max_length=100, repr=False)
    status: DraftStatus | None = None


DraftID = Annotated[
    str, StringConstraints(strict=True, min_length=1, max_length=80, pattern=r"^[A-Za-z0-9_-]+$")
]
