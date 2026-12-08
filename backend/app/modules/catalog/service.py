"""Service layer for Government Service Catalogue.

Orchestrates catalogue business rules, pagination clamping, input validation,
multilingual projection, and DTO conversion using DepartmentResponse,
ServiceSummaryResponse, and ServiceDetailResponse.
"""

import logging
from typing import Literal

from app.modules.catalog.models import (
    Department,
    GovernmentService,
    MultilingualText,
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
        srv = await self._repository.get_service(service_id)
        if not srv or not srv.is_published:
            return None

        target_lang, lang_fallback = self._resolve_language(lang)
        dept = await self._repository.get_department(srv.department_id)
        if not dept:
            return None

        detail = ServiceDetailResponse.from_domain(srv, dept, target_lang)
        if lang_fallback:
            detail = detail.model_copy(update={"fallback_applied": True})
        return detail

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
