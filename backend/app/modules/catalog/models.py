"""Domain models for the Government Service Catalogue.

All models are immutable and support Sinhala, Tamil, and English representations,
along with explicit source verification and demonstration safety metadata.
"""

from enum import StrEnum
from typing import Self

from pydantic import Field, model_validator

from app.shared.schemas.domain import DomainModel, SupportedLanguage


class ServiceCategory(StrEnum):
    """Broad citizen-centric classification for public services."""

    IDENTITY_AND_TRAVEL = "identity_and_travel"
    TAX_AND_REVENUE = "tax_and_revenue"
    CIVIL_REGISTRATION = "civil_registration"
    SOCIAL_WELFARE_AND_PENSIONS = "social_welfare_and_pensions"
    BUSINESS_AND_COMMERCE = "business_and_commerce"
    EDUCATION_AND_YOUTH = "education_and_youth"
    HEALTH_AND_WELLBEING = "health_and_wellbeing"


class VerificationStatus(StrEnum):
    """Source verification status for catalogue information."""

    VERIFIED_OFFICIAL = "verified_official"
    SYNTHETIC_DEMO = "synthetic_demo"
    UNVERIFIED = "unverified"


class FeeVerificationStatus(StrEnum):
    """Whether fee information was found and verified in official sources."""

    VERIFIED = "verified"
    NOT_LISTED = "not_listed"
    UNVERIFIED = "unverified"


class SourceReference(DomainModel):
    """Authoritative source consulted for a catalogue record."""

    title: str = Field(..., min_length=1)
    url: str = Field(..., min_length=1)
    accessed_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")


class MultilingualText(DomainModel):
    """Container for tri-lingual text supporting English, Sinhala, and Tamil."""

    en: str = Field(..., min_length=1, description="English text (mandatory canonical source)")
    si: str | None = Field(default=None, description="Sinhala text in Unicode")
    ta: str | None = Field(default=None, description="Tamil text in Unicode")

    def localize(self, language: SupportedLanguage) -> tuple[str, bool]:
        """Return localized text and whether the English fallback was used."""
        if language is SupportedLanguage.SINHALA and self.si and self.si.strip():
            return self.si.strip(), False
        if language is SupportedLanguage.TAMIL and self.ta and self.ta.strip():
            return self.ta.strip(), False
        # Default or fallback to English
        return self.en.strip(), (language is not SupportedLanguage.ENGLISH)


class SourceMetadata(DomainModel):
    """Verification and provenance metadata for government service information."""

    source_name: str = Field(
        ..., min_length=1, description="Official government department, gazette, or act"
    )
    source_url: str | None = Field(default=None, description="Official government web portal URL")
    last_reviewed_date: str = Field(
        ...,
        pattern=r"^\d{4}-\d{2}-\d{2}$",
        description="ISO 8601 date (YYYY-MM-DD) when information was verified",
    )
    verification_status: VerificationStatus = Field(default=VerificationStatus.SYNTHETIC_DEMO)
    effective_date: str | None = Field(
        default=None,
        pattern=r"^\d{4}-\d{2}-\d{2}$",
        description="Date when fee or procedure became effective",
    )
    review_due_date: str | None = Field(
        default=None,
        pattern=r"^\d{4}-\d{2}-\d{2}$",
        description="Date by which this information should be reviewed again",
    )
    source_references: list[SourceReference] = Field(default_factory=list)
    disclaimer: str = Field(
        default=(
            "DEMO ONLY — NOT AN OFFICIAL GOVERNMENT SERVICE. For demonstration and "
            "prototyping purposes only."
        ),
        description="Public notice clarifying source authority or demonstration status",
    )


class FeeItem(DomainModel):
    """Individual fee component of a government service."""

    fee_type: MultilingualText
    amount_lkr: float = Field(ge=0.0, description="Amount in Sri Lankan Rupees (LKR)")
    currency: str = Field(default="LKR", min_length=3, max_length=3)
    notes: MultilingualText | None = None


class FeeStructure(DomainModel):
    """Complete fee breakdown and payment methods."""

    is_free: bool = Field(default=False)
    fees: list[FeeItem] = Field(default_factory=list)
    verification_status: FeeVerificationStatus = Field(default=FeeVerificationStatus.UNVERIFIED)
    payment_methods: list[str] = Field(
        default_factory=list, description="Accepted payment modes, e.g. online, bank_deposit, cash"
    )

    @model_validator(mode="after")
    def validate_fees(self) -> Self:
        if self.is_free and any(fee.amount_lkr > 0 for fee in self.fees):
            raise ValueError("Service marked as free cannot have fees greater than zero")
        return self


class DocumentRequirement(DomainModel):
    """Specific document required to access or apply for a government service."""

    document_id: str = Field(..., min_length=1, pattern=r"^[a-z0-9_-]+$")
    name: MultilingualText
    description: MultilingualText | None = None
    is_mandatory: bool = Field(default=True)
    sample_available: bool = Field(default=False)
    notes: MultilingualText | None = None


class EligibilityCriterion(DomainModel):
    """Specific criterion a citizen must satisfy to be eligible."""

    criterion_id: str = Field(..., min_length=1, pattern=r"^[a-z0-9_-]+$")
    description: MultilingualText
    applies_to: str | None = None


class ApplicationStep(DomainModel):
    """One ordered step in a service application journey."""

    step_number: int = Field(ge=1)
    title: MultilingualText
    description: MultilingualText


class Department(DomainModel):
    """Public government department, ministry, or statutory body."""

    department_id: str = Field(..., min_length=1, pattern=r"^[a-z0-9_-]+$")
    code: str = Field(
        ..., min_length=2, max_length=10, description="Standard acronym, e.g. DIE, IRD, RGD, DOP"
    )
    name: MultilingualText
    description: MultilingualText
    contact_email: str | None = None
    contact_phone: str | None = None
    official_website: str | None = None
    office_address: MultilingualText | None = None
    is_active: bool = Field(default=True)
    record_version: int = Field(default=1, ge=1)
    record_updated_date: str | None = Field(
        default=None,
        pattern=r"^\d{4}-\d{2}-\d{2}$",
    )
    source_metadata: SourceMetadata


class GovernmentService(DomainModel):
    """Complete representation of a government service published in the catalogue."""

    service_id: str = Field(..., min_length=1, pattern=r"^[a-z0-9_-]+$")
    department_id: str = Field(..., min_length=1, pattern=r"^[a-z0-9_-]+$")
    category: ServiceCategory
    title: MultilingualText
    description: MultilingualText
    eligibility: list[EligibilityCriterion] = Field(default_factory=list)
    required_documents: list[DocumentRequirement] = Field(default_factory=list)
    application_steps: list[ApplicationStep] = Field(default_factory=list)
    fee_structure: FeeStructure
    processing_time: MultilingualText
    application_methods: list[str] = Field(
        default_factory=list, description="Methods: in_person, online, post, mobile_service"
    )
    official_url: str | None = None
    search_keywords: list[str] = Field(
        default_factory=list, description="Pre-computed search tokens in en, si, ta"
    )
    is_published: bool = Field(default=True)
    is_demo: bool = Field(default=True)
    record_version: int = Field(default=1, ge=1)
    record_updated_date: str | None = Field(
        default=None,
        pattern=r"^\d{4}-\d{2}-\d{2}$",
    )
    source_metadata: SourceMetadata

    @model_validator(mode="after")
    def validate_application_step_order(self) -> Self:
        step_numbers = [step.step_number for step in self.application_steps]
        if step_numbers != sorted(set(step_numbers)):
            raise ValueError("Application steps must have unique, increasing step numbers")
        return self
