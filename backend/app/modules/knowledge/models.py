"""Immutable, privacy-conscious domain records for supplementary knowledge."""

from datetime import timedelta
from typing import Annotated, Self
from urllib.parse import urlsplit

from pydantic import AfterValidator, Field, StringConstraints, field_validator, model_validator

from app.modules.catalog.models import MultilingualText
from app.modules.knowledge.enums import (
    PublicationState,
    SourceClassification,
    VerificationMethod,
)
from app.shared.schemas.domain import DomainModel, PositiveVersion, SupportedLanguage, UTCTimestamp

Identifier = Annotated[
    str,
    StringConstraints(strict=True, min_length=3, max_length=96, pattern=r"^[a-z0-9][a-z0-9_-]*$"),
]


def _validate_keyword(value: str) -> str:
    if not value.strip() or value != value.strip():
        raise ValueError("Keywords must be nonblank and have no surrounding whitespace")
    return value


Keyword = Annotated[
    str,
    StringConstraints(strict=True, min_length=1, max_length=100),
    AfterValidator(_validate_keyword),
]


class KnowledgeCatalogReference(DomainModel):
    """Stable links to canonical catalogue records; facts remain owned by catalogue."""

    service_id: Identifier | None = None
    department_id: Identifier


class SourceVerificationEvidence(DomainModel):
    """Minimal audit reference for a human review of a specific content version."""

    evidence_id: Identifier
    source_id: Identifier
    reviewer_ref: Identifier = Field(repr=False)
    reviewed_knowledge_id: Identifier
    reviewed_at: UTCTimestamp
    reviewed_content_version: PositiveVersion
    content_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    reviewed_source_ids: tuple[Identifier, ...] = Field(min_length=1, max_length=10)
    review_deadline: UTCTimestamp
    method: VerificationMethod


class SourceReference(DomainModel):
    """Source metadata only; a URL never proves source authenticity."""

    source_id: Identifier
    title: str = Field(strict=True, min_length=1, max_length=240, repr=False)
    url: str = Field(strict=True, min_length=1, max_length=2048, repr=False)
    classification: SourceClassification
    verified_at: UTCTimestamp | None = None
    effective_at: UTCTimestamp | None = None
    review_deadline: UTCTimestamp | None = None
    verification_evidence: SourceVerificationEvidence | None = Field(default=None, repr=False)

    @field_validator("url")
    @classmethod
    def validate_source_url(cls, value: str) -> str:
        """Accept secure absolute web URLs without credentials; never fetch them."""
        try:
            parsed = urlsplit(value)
            hostname = parsed.hostname
            _ = parsed.port
        except ValueError:
            raise ValueError("Source URL must be a valid absolute HTTPS URL") from None
        if (
            parsed.scheme.lower() != "https"
            or not hostname
            or parsed.username is not None
            or parsed.password is not None
            or any(character.isspace() or ord(character) < 32 for character in value)
        ):
            raise ValueError("Source URL must be a valid absolute HTTPS URL without credentials")
        return value

    @model_validator(mode="after")
    def validate_review_window(self) -> Self:
        if self.review_deadline is not None:
            if self.verified_at is None or self.review_deadline <= self.verified_at:
                raise ValueError("Review deadline must follow source verification")
            if self.review_deadline - self.verified_at > timedelta(days=90):
                raise ValueError("Source review deadline cannot exceed the 90-day prototype window")
        return self


class KnowledgeContentSegment(DomainModel):
    """A citable, language-specific supplementary explanation or instruction."""

    segment_id: Identifier
    language: SupportedLanguage
    content: str = Field(strict=True, min_length=1, max_length=8000, repr=False)
    source_ids: tuple[Identifier, ...] = Field(min_length=1)


class KnowledgePublicationMetadata(DomainModel):
    """Publication lifecycle; publication is separate from verification/freshness."""

    state: PublicationState
    published_at: UTCTimestamp | None = None
    archived_at: UTCTimestamp | None = None
    unavailable_at: UTCTimestamp | None = None

    @model_validator(mode="after")
    def validate_lifecycle_timestamps(self) -> Self:
        if self.state is PublicationState.DRAFT:
            if any((self.published_at, self.archived_at, self.unavailable_at)):
                raise ValueError("Draft records cannot have publication lifecycle timestamps")
        elif self.state is PublicationState.PUBLISHED:
            if self.published_at is None or self.archived_at or self.unavailable_at:
                raise ValueError("Published records require only published_at")
        elif self.state is PublicationState.ARCHIVED:
            if self.published_at is None or self.archived_at is None or self.unavailable_at:
                raise ValueError("Archived records require published_at and archived_at")
            if self.archived_at < self.published_at:
                raise ValueError("Archive time cannot precede publication time")
        elif self.state is PublicationState.UNAVAILABLE:
            if self.unavailable_at is None or self.archived_at is not None:
                raise ValueError(
                    "Unavailable records require unavailable_at only with optional publication"
                )
            if self.published_at is not None and self.unavailable_at < self.published_at:
                raise ValueError("Unavailable time cannot precede publication time")
        return self


class KnowledgeDocument(DomainModel):
    """Versioned supplementary knowledge with explicit provenance and content lineage."""

    knowledge_id: Identifier
    schema_version: PositiveVersion
    content_version: PositiveVersion
    topic: Identifier
    search_keywords: tuple[Keyword, ...] = ()
    responsible_department_id: Identifier
    catalogue_reference: KnowledgeCatalogReference | None = None
    classification: SourceClassification
    title: MultilingualText
    sources: tuple[SourceReference, ...] = Field(min_length=1, max_length=10, repr=False)
    segments: tuple[KnowledgeContentSegment, ...] = Field(min_length=1, max_length=100, repr=False)
    publication: KnowledgePublicationMetadata
    created_at: UTCTimestamp
    updated_at: UTCTimestamp

    @model_validator(mode="after")
    def validate_document_integrity(self) -> Self:
        if (
            self.catalogue_reference is not None
            and self.catalogue_reference.department_id != self.responsible_department_id
        ):
            raise ValueError("Catalogue and responsible department references must agree")
        if self.updated_at < self.created_at:
            raise ValueError("updated_at cannot precede created_at")
        if self.publication.published_at and self.publication.published_at > self.updated_at:
            raise ValueError("Publication time cannot follow updated_at")
        if self.publication.archived_at and self.publication.archived_at > self.updated_at:
            raise ValueError("Archive time cannot follow updated_at")
        if self.publication.unavailable_at and self.publication.unavailable_at > self.updated_at:
            raise ValueError("Unavailable time cannot follow updated_at")

        source_ids = [source.source_id for source in self.sources]
        segment_ids = [segment.segment_id for segment in self.segments]
        if len(source_ids) != len(set(source_ids)) or len(segment_ids) != len(set(segment_ids)):
            raise ValueError("Source and segment identifiers must be unique within a document")
        if len(self.search_keywords) != len(set(self.search_keywords)):
            raise ValueError("Search keywords must be unique within a document")
        if any(source.classification is not self.classification for source in self.sources):
            raise ValueError("Document and source classifications must agree")
        known_sources = set(source_ids)
        sorted_source_ids = tuple(sorted(source_ids))
        if any(not set(segment.source_ids).issubset(known_sources) for segment in self.segments):
            raise ValueError("Every segment source reference must exist on the document")

        for source in self.sources:
            if source.verified_at is not None and source.verified_at > self.updated_at:
                raise ValueError("Verification time cannot follow updated_at")
            evidence = source.verification_evidence
            if evidence is not None and (
                evidence.source_id != source.source_id
                or evidence.reviewed_knowledge_id != self.knowledge_id
                or evidence.reviewed_at != source.verified_at
                or evidence.reviewed_content_version != self.content_version
                or evidence.review_deadline != source.review_deadline
                or evidence.reviewed_source_ids != sorted_source_ids
            ):
                raise ValueError("Verification evidence must match source and content version")
        return self
