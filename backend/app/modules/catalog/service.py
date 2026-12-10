"""Service layer for Government Service Catalogue.

Orchestrates catalogue business rules, pagination clamping, input validation,
multilingual projection, and DTO conversion using DepartmentResponse,
ServiceSummaryResponse, and ServiceDetailResponse.
"""

import logging
from dataclasses import dataclass
from typing import Literal

from app.modules.catalog.models import (
    ServiceCategory,
)
from app.modules.catalog.repository import CatalogRepository
from app.modules.catalog.schemas import (
    DepartmentListResponse,
    DepartmentResponse,
    ServiceDetailResponse,
    ServiceListResponse,
    ServiceSearchResponse,
    ServiceSummaryResponse,
)
from app.shared.schemas.domain import SupportedLanguage

logger = logging.getLogger(__name__)

LanguageCode = Literal["en", "si", "ta"]
DEFAULT_LANGUAGE = SupportedLanguage.ENGLISH
MAX_PAGE_SIZE = 50
DEFAULT_PAGE_SIZE = 20


@dataclass(frozen=True, slots=True)
class ServiceFieldFallbacks:
    """Fallback state for the localized fields in one catalogue service record."""

    title: bool
    description: bool
    department_name: bool
    application_steps: bool
    required_documents: bool
    eligibility: bool
    fees: bool
    processing_time: bool
    department_description: bool
    department_address: bool
    unsupported_language: bool = False

    @property
    def journey_preview(self) -> bool:
        """Whether any localized field projected by Journey Preview used fallback."""
        return any(
            (
                self.title,
                self.description,
                self.department_name,
                self.application_steps,
                self.required_documents,
                self.unsupported_language,
            )
        )


class CatalogService:
    """Business logic service for government service discovery and catalogue exploration."""

    def __init__(self, repository: CatalogRepository) -> None:
        self._repository = repository

    def _resolve_language(self, lang: str | None) -> tuple[SupportedLanguage, bool]:
        """Resolves target language and indicates whether fallback occurred."""
        if not lang:
            return DEFAULT_LANGUAGE, False
        cleaned = lang.strip().lower()
        if cleaned == "si":
            return SupportedLanguage.SINHALA, False
        if cleaned == "ta":
            return SupportedLanguage.TAMIL, False
        if cleaned == "en":
            return SupportedLanguage.ENGLISH, False
        return DEFAULT_LANGUAGE, True

    async def list_services(
        self,
        category: ServiceCategory | None = None,
        department_id: str | None = None,
        lang: str | None = None,
        limit: int = DEFAULT_PAGE_SIZE,
        offset: int = 0,
    ) -> ServiceListResponse:
        target_lang, lang_fallback = self._resolve_language(lang)
        safe_limit = max(1, min(limit, MAX_PAGE_SIZE))
        safe_offset = max(0, offset)

        services, total = await self._repository.list_services(
            category=category,
            department_id=department_id,
            limit=safe_limit,
            offset=safe_offset,
            published_only=True,
        )

        items: list[ServiceSummaryResponse] = []
        for s in services:
            dept = await self._repository.get_department(s.department_id)
            summary = ServiceSummaryResponse.from_domain(s, dept, target_lang)
            if lang_fallback:
                # Override fallback_applied to True if language param was unknown
                summary = summary.model_copy(update={"fallback_applied": True})
            items.append(summary)

        return ServiceListResponse(
            items=items,
            total=total,
            limit=safe_limit,
            offset=safe_offset,
            selected_language=target_lang,
            fallback_applied=lang_fallback or any(i.fallback_applied for i in items),
        )

    async def get_service(
        self, service_id: str, lang: str | None = None
    ) -> ServiceDetailResponse | None:
        detail, _ = await self.get_service_with_fallbacks(service_id, lang)
        return detail

    async def get_service_with_fallbacks(
        self, service_id: str, lang: str | None = None
    ) -> tuple[ServiceDetailResponse | None, ServiceFieldFallbacks | None]:
        """Return the service projection and per-field fallback metadata from one read."""
        srv = await self._repository.get_service(service_id)
        if not srv or not srv.is_published:
            return None, None

        target_lang, lang_fallback = self._resolve_language(lang)
        dept = await self._repository.get_department(srv.department_id)
        if not dept:
            return None, None

        detail = ServiceDetailResponse.from_domain(srv, dept, target_lang)
        if lang_fallback:
            detail = detail.model_copy(update={"fallback_applied": True})

        title_fallback = srv.title.localize(target_lang)[1]
        description_fallback = srv.description.localize(target_lang)[1]
        department_name_fallback = dept.name.localize(target_lang)[1]
        department_description_fallback = dept.description.localize(target_lang)[1]
        department_address_fallback = (
            dept.office_address.localize(target_lang)[1] if dept.office_address else False
        )
        steps_fallback = any(
            step.title.localize(target_lang)[1] or step.description.localize(target_lang)[1]
            for step in srv.application_steps
        )
        documents_fallback = any(
            document.name.localize(target_lang)[1]
            or (document.description is not None and document.description.localize(target_lang)[1])
            or (document.notes is not None and document.notes.localize(target_lang)[1])
            for document in srv.required_documents
        )
        eligibility_fallback = any(
            criterion.description.localize(target_lang)[1] for criterion in srv.eligibility
        )
        fees_fallback = any(
            item.fee_type.localize(target_lang)[1]
            or (item.notes is not None and item.notes.localize(target_lang)[1])
            for item in srv.fee_structure.fees
        )
        processing_time_fallback = srv.processing_time.localize(target_lang)[1]
        fallbacks = ServiceFieldFallbacks(
            title=title_fallback,
            description=description_fallback,
            department_name=department_name_fallback,
            application_steps=steps_fallback,
            required_documents=documents_fallback,
            eligibility=eligibility_fallback,
            fees=fees_fallback,
            processing_time=processing_time_fallback,
            department_description=department_description_fallback,
            department_address=department_address_fallback,
            unsupported_language=lang_fallback,
        )
        return detail, fallbacks

    async def search_services(
        self,
        query: str,
        category: ServiceCategory | None = None,
        department_id: str | None = None,
        lang: str | None = None,
        limit: int = DEFAULT_PAGE_SIZE,
        offset: int = 0,
    ) -> ServiceSearchResponse:
        target_lang, lang_fallback = self._resolve_language(lang)
        safe_limit = max(1, min(limit, MAX_PAGE_SIZE))
        safe_offset = max(0, offset)

        services, total = await self._repository.search_services(
            query=query,
            category=category,
            department_id=department_id,
            limit=safe_limit,
            offset=safe_offset,
            published_only=True,
        )

        items: list[ServiceSummaryResponse] = []
        for s in services:
            dept = await self._repository.get_department(s.department_id)
            summary = ServiceSummaryResponse.from_domain(s, dept, target_lang)
            if lang_fallback:
                summary = summary.model_copy(update={"fallback_applied": True})
            items.append(summary)

        return ServiceSearchResponse(
            query=query,
            items=items,
            total=total,
            limit=safe_limit,
            offset=safe_offset,
            selected_language=target_lang,
        )

    async def list_departments(
        self,
        lang: str | None = None,
        limit: int = DEFAULT_PAGE_SIZE,
        offset: int = 0,
    ) -> DepartmentListResponse:
        target_lang, lang_fallback = self._resolve_language(lang)
        safe_limit = max(1, min(limit, MAX_PAGE_SIZE))
        safe_offset = max(0, offset)

        depts, total = await self._repository.list_departments(
            limit=safe_limit,
            offset=safe_offset,
            active_only=True,
        )

        items = [DepartmentResponse.from_domain(d, target_lang) for d in depts]
        if lang_fallback:
            items = [item.model_copy(update={"fallback_applied": True}) for item in items]

        return DepartmentListResponse(
            items=items,
            total=total,
            limit=safe_limit,
            offset=safe_offset,
            selected_language=target_lang,
        )

    async def get_department(
        self, department_id: str, lang: str | None = None
    ) -> DepartmentResponse | None:
        dept = await self._repository.get_department(department_id)
        if not dept or not dept.is_active:
            return None

        target_lang, lang_fallback = self._resolve_language(lang)
        projected = DepartmentResponse.from_domain(dept, target_lang)
        if lang_fallback:
            projected = projected.model_copy(update={"fallback_applied": True})
        return projected
