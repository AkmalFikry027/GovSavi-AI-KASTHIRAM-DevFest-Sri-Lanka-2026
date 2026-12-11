"""API response and projection schemas for the Government Service Catalogue.

All responses project localized text based on the client's requested language
(Sinhala, Tamil, or English) with explicit fallback reporting.
"""

from pydantic import BaseModel, ConfigDict, Field

from app.modules.catalog.models import (
    ApplicationStep,
    Department,
    DocumentRequirement,
    EligibilityCriterion,
    FeeItem,
    FeeStructure,
    FeeVerificationStatus,
    GovernmentService,
    ServiceCategory,
    SourceMetadata,
    SourceReference,
)
from app.shared.schemas.domain import SupportedLanguage


class CatalogBaseSchema(BaseModel):
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)


class SourceMetadataResponse(CatalogBaseSchema):
    source_name: str
    source_url: str | None
    last_reviewed_date: str
    verification_status: str
    effective_date: str | None
    review_due_date: str | None
    disclaimer: str
    source_references: list[SourceReference]

    @classmethod
    def from_domain(cls, meta: SourceMetadata) -> "SourceMetadataResponse":
        return cls(
            source_name=meta.source_name,
            source_url=meta.source_url,
            last_reviewed_date=meta.last_reviewed_date,
            verification_status=meta.verification_status.value,
            effective_date=meta.effective_date,
            review_due_date=meta.review_due_date,
            disclaimer=meta.disclaimer,
            source_references=meta.source_references,
        )


class DepartmentResponse(CatalogBaseSchema):
    department_id: str
    code: str
    name: str
    description: str
    contact_email: str | None
    contact_phone: str | None
    official_website: str | None
    office_address: str | None
    source_name: str
    source_url: str | None
    verification_status: str
    last_reviewed_date: str
    review_due_date: str | None
    source_references: list[SourceReference]
    record_version: int
    record_updated_date: str | None
    selected_language: SupportedLanguage
    fallback_applied: bool

    @classmethod
    def from_domain(cls, dept: Department, lang: SupportedLanguage) -> "DepartmentResponse":
        name_text, name_fb = dept.name.localize(lang)
        desc_text, desc_fb = dept.description.localize(lang)
        addr_text, addr_fb = (
            dept.office_address.localize(lang) if dept.office_address else (None, False)
        )
        return cls(
            department_id=dept.department_id,
            code=dept.code,
            name=name_text,
            description=desc_text,
            contact_email=dept.contact_email,
            contact_phone=dept.contact_phone,
            official_website=dept.official_website,
            office_address=addr_text,
            source_name=dept.source_metadata.source_name,
            source_url=dept.source_metadata.source_url,
            verification_status=dept.source_metadata.verification_status.value,
            last_reviewed_date=dept.source_metadata.last_reviewed_date,
            review_due_date=dept.source_metadata.review_due_date,
            source_references=dept.source_metadata.source_references,
            record_version=dept.record_version,
            record_updated_date=dept.record_updated_date,
            selected_language=lang,
            fallback_applied=name_fb or desc_fb or addr_fb,
        )


class DepartmentListResponse(CatalogBaseSchema):
    items: list[DepartmentResponse]
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)
    selected_language: SupportedLanguage


class DocumentRequirementResponse(CatalogBaseSchema):
    document_id: str
    name: str
    description: str | None
    is_mandatory: bool
    sample_available: bool
    notes: str | None

    @classmethod
    def from_domain(
        cls, req: DocumentRequirement, lang: SupportedLanguage
    ) -> tuple["DocumentRequirementResponse", bool]:
        name_text, name_fb = req.name.localize(lang)
        desc_text, desc_fb = req.description.localize(lang) if req.description else (None, False)
        notes_text, notes_fb = req.notes.localize(lang) if req.notes else (None, False)
        item = cls(
            document_id=req.document_id,
            name=name_text,
            description=desc_text,
            is_mandatory=req.is_mandatory,
            sample_available=req.sample_available,
            notes=notes_text,
        )
        return item, (name_fb or desc_fb or notes_fb)


class EligibilityCriterionResponse(CatalogBaseSchema):
    criterion_id: str
    description: str
    applies_to: str | None

    @classmethod
    def from_domain(
        cls, crit: EligibilityCriterion, lang: SupportedLanguage
    ) -> tuple["EligibilityCriterionResponse", bool]:
        desc_text, desc_fb = crit.description.localize(lang)
        return cls(
            criterion_id=crit.criterion_id,
            description=desc_text,
            applies_to=crit.applies_to,
        ), desc_fb


class ApplicationStepResponse(CatalogBaseSchema):
    step_number: int
    title: str
    description: str

    @classmethod
    def from_domain(
        cls, step: ApplicationStep, lang: SupportedLanguage
    ) -> tuple["ApplicationStepResponse", bool]:
        title, title_fb = step.title.localize(lang)
        description, description_fb = step.description.localize(lang)
        return (
            cls(
                step_number=step.step_number,
                title=title,
                description=description,
            ),
            title_fb or description_fb,
        )


class FeeItemResponse(CatalogBaseSchema):
    fee_type: str
    amount_lkr: float
    currency: str
    notes: str | None

    @classmethod
    def from_domain(cls, fee: FeeItem, lang: SupportedLanguage) -> tuple["FeeItemResponse", bool]:
        type_text, type_fb = fee.fee_type.localize(lang)
        notes_text, notes_fb = fee.notes.localize(lang) if fee.notes else (None, False)
        return cls(
            fee_type=type_text,
            amount_lkr=fee.amount_lkr,
            currency=fee.currency,
            notes=notes_text,
        ), (type_fb or notes_fb)


class FeeStructureResponse(CatalogBaseSchema):
    is_free: bool
    fees: list[FeeItemResponse]
    verification_status: FeeVerificationStatus
    payment_methods: list[str]

    @classmethod
    def from_domain(
        cls, structure: FeeStructure, lang: SupportedLanguage
    ) -> tuple["FeeStructureResponse", bool]:
        any_fb = False
        items: list[FeeItemResponse] = []
        for fee in structure.fees:
            item, fb = FeeItemResponse.from_domain(fee, lang)
            items.append(item)
            if fb:
                any_fb = True
        return cls(
            is_free=structure.is_free,
            fees=items,
            verification_status=structure.verification_status,
            payment_methods=structure.payment_methods,
        ), any_fb


class ServiceSummaryResponse(CatalogBaseSchema):
    service_id: str
    department_id: str
    department_name: str
    category: ServiceCategory
    title: str
    description: str
    processing_time: str
    is_free: bool
    is_demo: bool
    application_methods: list[str]
    source_name: str
    source_references: list[SourceReference]
    verification_status: str
    last_reviewed_date: str
    review_due_date: str | None
    record_version: int
    record_updated_date: str | None
    selected_language: SupportedLanguage
    fallback_applied: bool

    @classmethod
    def from_domain(
        cls,
        service: GovernmentService,
        department: Department | None,
        lang: SupportedLanguage,
    ) -> "ServiceSummaryResponse":
        title_text, title_fb = service.title.localize(lang)
        desc_text, desc_fb = service.description.localize(lang)
        proc_text, proc_fb = service.processing_time.localize(lang)
        dept_name, dept_fb = (
            department.name.localize(lang) if department else (service.department_id, False)
        )
        return cls(
            service_id=service.service_id,
            department_id=service.department_id,
            department_name=dept_name,
            category=service.category,
            title=title_text,
            description=desc_text,
            processing_time=proc_text,
            is_free=service.fee_structure.is_free,
            is_demo=service.is_demo,
            application_methods=service.application_methods,
            source_name=service.source_metadata.source_name,
            source_references=service.source_metadata.source_references,
            verification_status=service.source_metadata.verification_status.value,
            last_reviewed_date=service.source_metadata.last_reviewed_date,
            review_due_date=service.source_metadata.review_due_date,
            record_version=service.record_version,
            record_updated_date=service.record_updated_date,
            selected_language=lang,
            fallback_applied=title_fb or desc_fb or proc_fb or dept_fb,
        )


class ServiceDetailResponse(CatalogBaseSchema):
    service_id: str
    department_id: str
    department: DepartmentResponse
    category: ServiceCategory
    title: str
    description: str
    eligibility: list[EligibilityCriterionResponse]
    required_documents: list[DocumentRequirementResponse]
    application_steps: list[ApplicationStepResponse]
    fee_structure: FeeStructureResponse
    processing_time: str
    application_methods: list[str]
    official_url: str | None
    is_published: bool
    is_demo: bool
    record_version: int
    record_updated_date: str | None
    source_metadata: SourceMetadataResponse
    selected_language: SupportedLanguage
    fallback_applied: bool

    @classmethod
    def from_domain(
        cls,
        service: GovernmentService,
        department: Department,
        lang: SupportedLanguage,
    ) -> "ServiceDetailResponse":
        title_text, title_fb = service.title.localize(lang)
        desc_text, desc_fb = service.description.localize(lang)
        proc_text, proc_fb = service.processing_time.localize(lang)

        dept_resp = DepartmentResponse.from_domain(department, lang)

        eligibility_items: list[EligibilityCriterionResponse] = []
        any_crit_fb = False
        for crit in service.eligibility:
            item, fb = EligibilityCriterionResponse.from_domain(crit, lang)
            eligibility_items.append(item)
            if fb:
                any_crit_fb = True

        doc_items: list[DocumentRequirementResponse] = []
        any_doc_fb = False
        for doc in service.required_documents:
            d_item, fb = DocumentRequirementResponse.from_domain(doc, lang)
            doc_items.append(d_item)
            if fb:
                any_doc_fb = True

        step_items: list[ApplicationStepResponse] = []
        any_step_fb = False
        for step in service.application_steps:
            step_item, step_fb = ApplicationStepResponse.from_domain(step, lang)
            step_items.append(step_item)
            if step_fb:
                any_step_fb = True

        fees_resp, fees_fb = FeeStructureResponse.from_domain(service.fee_structure, lang)

        total_fallback = (
            title_fb
            or desc_fb
            or proc_fb
            or dept_resp.fallback_applied
            or any_crit_fb
            or any_doc_fb
            or any_step_fb
            or fees_fb
        )

        return cls(
            service_id=service.service_id,
            department_id=service.department_id,
            department=dept_resp,
            category=service.category,
            title=title_text,
            description=desc_text,
            eligibility=eligibility_items,
            required_documents=doc_items,
            application_steps=step_items,
            fee_structure=fees_resp,
            processing_time=proc_text,
            application_methods=service.application_methods,
            official_url=service.official_url,
            is_published=service.is_published,
            is_demo=service.is_demo,
            record_version=service.record_version,
            record_updated_date=service.record_updated_date,
            source_metadata=SourceMetadataResponse.from_domain(service.source_metadata),
            selected_language=lang,
            fallback_applied=total_fallback,
        )


class ServiceListResponse(CatalogBaseSchema):
    items: list[ServiceSummaryResponse]
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)
    selected_language: SupportedLanguage
    fallback_applied: bool


class ServiceSearchResponse(CatalogBaseSchema):
    query: str
    items: list[ServiceSummaryResponse]
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)
    selected_language: SupportedLanguage
