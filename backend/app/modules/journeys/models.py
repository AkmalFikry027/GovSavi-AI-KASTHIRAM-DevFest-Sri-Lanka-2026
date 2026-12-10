"""Typed, non-persistent journey preview models."""

from typing import Literal

from pydantic import Field

from app.modules.catalog.models import SourceReference, VerificationStatus
from app.shared.schemas.domain import DomainModel, SupportedLanguage


class JourneyServiceReference(DomainModel):
    service_id: str
    department_id: str
    department_name: str
    title: str
    description: str
    record_version: int = Field(ge=1)
    verification_status: VerificationStatus
    is_demo: bool


class JourneyStepPreview(DomainModel):
    step_number: int = Field(ge=1)
    title: str
    description: str


class JourneyRequiredDocument(DomainModel):
    document_id: str
    name: str
    description: str | None
    is_mandatory: bool
    sample_available: bool
    notes: str | None


class JourneyProvenance(DomainModel):
    source_name: str
    source_url: str | None
    last_reviewed_date: str
    review_due_date: str | None
    verification_status: VerificationStatus
    source_references: tuple[SourceReference, ...]


class JourneyPreview(DomainModel):
    preview_id: str
    persistent: Literal[False] = False
    service: JourneyServiceReference
    steps: tuple[JourneyStepPreview, ...]
    required_documents: tuple[JourneyRequiredDocument, ...]
    selected_language: SupportedLanguage
    fallback_applied: bool
    provenance: JourneyProvenance
    is_demo: bool
    disclaimer: str
    missing_information: tuple[
        Literal["application_steps", "required_documents", "source_references"], ...
    ]
