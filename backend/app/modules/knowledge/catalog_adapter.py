"""Read-through adapter that leaves every service fact owned by the catalogue."""

from typing import Literal

from pydantic import Field

from app.core.security.safety_policy import Operation, SafetyPolicy
from app.modules.catalog.models import (
    Department,
    GovernmentService,
    VerificationStatus,
)
from app.modules.catalog.repository import CatalogRepository
from app.modules.knowledge.enums import RetrievalMode
from app.shared.schemas.domain import DomainModel, SupportedLanguage

MAX_CATALOG_CANDIDATES = 100
_DEMO_LABELS = {
    SupportedLanguage.ENGLISH: "SYNTHETIC DEMONSTRATION — NOT VERIFIED GOVERNMENT INFORMATION.",
    SupportedLanguage.SINHALA: "කල්පිත ආදර්ශ තොරතුරු — සත්‍යාපිත රාජ්‍ය තොරතුරු නොවේ.",
    SupportedLanguage.TAMIL: "கற்பனை மாதிரி தகவல் — சரிபார்க்கப்பட்ட அரசாங்கத் தகவல் அல்ல.",
}
CatalogueSection = Literal[
    "summary", "eligibility", "documents", "fees", "processing", "application_methods"
]


class CatalogueCandidate(DomainModel):
    """Ephemeral view of canonical catalogue fields for relevance scoring."""

    service_id: str
    department_id: str
    segment_id: str
    section: CatalogueSection
    title: str
    content: str = Field(repr=False)
    content_language: SupportedLanguage
    matching_fields: tuple[str, ...] = Field(repr=False)
    source_ids: tuple[str, ...]
    classification: VerificationStatus
    content_version: None = None
    is_synthetic_demo: bool


class CatalogueAdapter:
    """Expose catalogue fields for search while enforcing strict demo-only trust."""

    def __init__(self, repository: CatalogRepository, safety_policy: SafetyPolicy) -> None:
        self._repository = repository
        self._safety_policy = safety_policy

    async def candidates(
        self,
        *,
        query: str,
        mode: RetrievalMode,
        demo_context: bool,
        service_id: str | None = None,
        department_id: str | None = None,
        limit: int = 20,
    ) -> list[CatalogueCandidate]:
        bounded_limit = max(1, min(limit, MAX_CATALOG_CANDIDATES))
        if mode is RetrievalMode.FACTUAL:
            # Catalogue records have no trusted review registry, content fingerprint,
            # or versioned freshness evidence yet. Do not infer factual trust.
            return []
        if not demo_context:
            return []
        if not self._safety_policy.evaluate(Operation.SYNTHETIC_KNOWLEDGE_RETRIEVAL).permitted:
            return []

        if service_id is not None:
            service = await self._repository.get_service(service_id)
            services = [service] if service is not None else []
        elif department_id is not None:
            services, _ = await self._repository.list_services(
                department_id=department_id,
                limit=bounded_limit,
                published_only=True,
            )
        elif query.strip():
            services, _ = await self._repository.search_services(
                query=query,
                limit=bounded_limit,
                published_only=True,
            )
        else:
            services = []

        items: list[CatalogueCandidate] = []
        for service in services[:bounded_limit]:
            if (
                service is None
                or not service.is_published
                or not service.is_demo
                or service.source_metadata.verification_status
                is not VerificationStatus.SYNTHETIC_DEMO
                or (department_id is not None and service.department_id != department_id)
            ):
                continue
            department = await self._repository.get_department(service.department_id)
            items.extend(self._segments(service, department))
        return items

    def _segments(
        self,
        service: GovernmentService,
        department: Department | None,
    ) -> list[CatalogueCandidate]:
        source_id = service.service_id
        source_ids = (source_id,)
        matching_fields = (
            service.service_id,
            service.department_id,
            service.category.value,
            *service.search_keywords,
            service.title.en,
            service.title.si or "",
            service.title.ta or "",
            service.description.en,
            service.description.si or "",
            service.description.ta or "",
            department.department_id if department else "",
            department.name.en if department else "",
            department.name.si or "" if department else "",
            department.name.ta or "" if department else "",
        )
        segments: list[CatalogueCandidate] = []

        def append(
            section: CatalogueSection,
            identifier: str,
            title: str,
            text: str,
            language: SupportedLanguage,
        ) -> None:
            if not text.strip():
                return
            segments.append(
                CatalogueCandidate(
                    service_id=service.service_id,
                    department_id=service.department_id,
                    segment_id=f"catalog_{service.service_id}_{identifier}_{language.value}",
                    section=section,
                    title=title,
                    content=f"{_DEMO_LABELS[language]} {text.strip()}",
                    content_language=language,
                    matching_fields=matching_fields,
                    source_ids=source_ids,
                    classification=service.source_metadata.verification_status,
                    is_synthetic_demo=True,
                )
            )

        for language in SupportedLanguage:
            title_text, title_fallback = service.title.localize(language)
            if title_fallback and language is not SupportedLanguage.ENGLISH:
                continue
            description, description_fallback = service.description.localize(language)
            content = (
                title_text
                if description_fallback and language is not SupportedLanguage.ENGLISH
                else f"{title_text}. {description}"
            )
            append(
                "summary",
                "summary",
                title_text,
                content,
                language,
            )

        for language in SupportedLanguage:
            for criterion in service.eligibility:
                text, fallback = criterion.description.localize(language)
                if not fallback or language is SupportedLanguage.ENGLISH:
                    append("eligibility", criterion.criterion_id, "Eligibility", text, language)
            for document in service.required_documents:
                name, name_fallback = document.name.localize(language)
                description = ""
                if document.description is not None:
                    description, description_fallback = document.description.localize(language)
                    if description_fallback and language is not SupportedLanguage.ENGLISH:
                        description = ""
                if not name_fallback or language is SupportedLanguage.ENGLISH:
                    append(
                        "documents",
                        document.document_id,
                        name,
                        f"{name}. {description}".strip(),
                        language,
                    )
            processing, processing_fallback = service.processing_time.localize(language)
            if not processing_fallback or language is SupportedLanguage.ENGLISH:
                append("processing", "processing", "Processing information", processing, language)
            methods = ", ".join(service.application_methods)
            if methods:
                append(
                    "application_methods",
                    "methods",
                    "Application methods",
                    methods,
                    SupportedLanguage.ENGLISH,
                )
            for index, fee in enumerate(service.fee_structure.fees):
                fee_type, fee_fallback = fee.fee_type.localize(language)
                if not fee_fallback or language is SupportedLanguage.ENGLISH:
                    append(
                        "fees",
                        f"fee_{index}",
                        fee_type,
                        f"{fee_type}: {fee.amount_lkr:g} {fee.currency}",
                        language,
                    )
        return segments
