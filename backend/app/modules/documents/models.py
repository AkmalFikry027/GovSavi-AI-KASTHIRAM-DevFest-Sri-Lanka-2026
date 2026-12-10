"""Synthetic-only document assistance contracts; no file contents are accepted."""

from enum import StrEnum
from typing import Literal

from pydantic import Field, field_validator

from app.modules.catalog.models import SourceReference
from app.shared.schemas.domain import DomainModel, PositiveVersion, SupportedLanguage, UTCTimestamp


class DocumentChecklistStatus(StrEnum):
    MISSING = "missing"
    PREPARED = "prepared"
    CHECKED = "checked"


class DocumentReferenceKind(StrEnum):
    SYNTHETIC_SAMPLE = "synthetic_sample"
    MANUAL_REFERENCE = "manual_reference"


class SyntheticDocumentReference(DomainModel):
    reference_id: str
    document_id: str
    kind: DocumentReferenceKind
    is_synthetic: Literal[True] = True
    created_at: UTCTimestamp
    expires_at: UTCTimestamp | None = None


class SyntheticExtractionResult(DomainModel):
    reference_id: str
    source: Literal["synthetic_sample"] = "synthetic_sample"
    is_synthetic: Literal[True] = True
    fields: dict[str, str] = Field(repr=False, max_length=5)
    corrected_fields: tuple[str, ...] = ()


class ApplicationDocumentItem(DomainModel):
    document_id: str
    name: str
    description: str | None
    is_mandatory: bool
    sample_available: bool
    notes: str | None
    status: DocumentChecklistStatus = DocumentChecklistStatus.MISSING
    reference: SyntheticDocumentReference | None = None
    sample_extraction: SyntheticExtractionResult | None = None


class DocumentQualityGuidance(DomainModel):
    selected_language: SupportedLanguage
    items: tuple[str, ...]
    disclaimer: str


class DocumentChecklistResponse(DomainModel):
    draft_id: str
    draft_version: int
    items: tuple[ApplicationDocumentItem, ...]
    missing_required_document_ids: tuple[str, ...]
    quality_guidance: DocumentQualityGuidance
    disclaimer: str
    catalogue_record_version: PositiveVersion
    source_name: str
    source_url: str | None
    verification_status: str
    last_reviewed_date: str
    review_due_date: str | None
    source_references: tuple[SourceReference, ...]


class SyntheticSampleResponse(DomainModel):
    draft_id: str
    draft_version: int
    document: ApplicationDocumentItem
    disclaimer: str


class DocumentStatusUpdate(DomainModel):
    expected_version: PositiveVersion
    status: DocumentChecklistStatus


class SyntheticSampleRequest(DomainModel):
    expected_version: PositiveVersion


class SyntheticCorrectionRequest(DomainModel):
    expected_version: PositiveVersion
    reference_id: str = Field(pattern=r"^demo-[a-f0-9]{32}$", max_length=37)
    corrections: dict[str, str] = Field(min_length=1, max_length=2, repr=False)

    @field_validator("corrections")
    @classmethod
    def bound_corrections(cls, corrections: dict[str, str]) -> dict[str, str]:
        if any(
            key not in {"sample_code", "sample_date"} or len(value) > 32 or not value.strip()
            for key, value in corrections.items()
        ):
            raise ValueError("Only bounded synthetic sample fields can be corrected")
        return corrections
