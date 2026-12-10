"""Firestore repository adapter for Government Service Catalogue.

Uses the project's FirestoreClientProvider abstraction to store and query
services and departments in Cloud Firestore collections:
- `government_services`
- `government_departments`
"""

import logging
from typing import Any

from google.cloud.firestore_v1.base_query import FieldFilter

from app.db.firestore import FirestoreClientProvider
from app.modules.catalog.models import (
    Department,
    GovernmentService,
    ServiceCategory,
)
from app.modules.catalog.repository import CatalogRepository
from app.modules.catalog.search import expand_search_terms

logger = logging.getLogger(__name__)

SERVICES_COLLECTION = "government_services"
DEPARTMENTS_COLLECTION = "government_departments"
MAX_PAGE_SIZE = 50


class FirestoreCatalogRepository(CatalogRepository):
    """Cloud Firestore implementation of CatalogRepository."""

    def __init__(self, provider: FirestoreClientProvider) -> None:
        self._provider = provider

    def _get_client(self) -> Any:
        try:
            return self._provider.get_client()
        except Exception as exc:
            logger.error(
                "Catalogue Firestore client acquisition failed (error_type=%s)",
                type(exc).__name__,
            )
            raise RuntimeError("Database connection unavailable") from None

    @staticmethod
    def _count(query: Any) -> int:
        """Return an exact filtered count without downloading matching documents."""
        results = query.count(alias="total").get()
        if not results:
            return 0
        result = results[0]
        if isinstance(result, list | tuple):
            if not result:
                return 0
            result = result[0]
        return int(result.value)

    @staticmethod
    def _where(query: Any, field: str, operator: str, value: Any) -> Any:
        """Build a Firestore filter without the deprecated positional where API."""
        return query.where(filter=FieldFilter(field, operator, value))

    @staticmethod
    def _page_query(query: Any, *, id_field: str, limit: int, offset: int) -> Any:
        """Apply stable ordering and enforce a hard document-read limit."""
        safe_limit = min(max(limit, 1), MAX_PAGE_SIZE)
        safe_offset = max(offset, 0)
        return query.order_by(id_field).offset(safe_offset).limit(safe_limit)

    async def list_services(
        self,
        category: ServiceCategory | None = None,
        department_id: str | None = None,
        limit: int = 20,
        offset: int = 0,
        published_only: bool = True,
    ) -> tuple[list[GovernmentService], int]:
        client = self._get_client()
        try:
            query = client.collection(SERVICES_COLLECTION)
            if published_only:
                query = self._where(query, "is_published", "==", True)
            if category:
                query = self._where(query, "category", "==", category.value)
            if department_id:
                query = self._where(query, "department_id", "==", department_id)

            total = self._count(query)
            paged_query = self._page_query(query, id_field="service_id", limit=limit, offset=offset)

            services: list[GovernmentService] = []
            for doc in paged_query.stream():
                data = doc.to_dict()
                if data:
                    services.append(GovernmentService.model_validate(data))
            return services, total
        except Exception as exc:
            logger.error(
                "Catalogue service query failed (error_type=%s)",
                type(exc).__name__,
            )
            raise RuntimeError("Failed to query catalogue services") from None

    async def get_service(self, service_id: str) -> GovernmentService | None:
        client = self._get_client()
        try:
            doc_ref = client.collection(SERVICES_COLLECTION).document(service_id)
            doc = doc_ref.get()
            if not doc.exists:
                return None
            data = doc.to_dict()
            return GovernmentService.model_validate(data) if data else None
        except Exception as exc:
            logger.error(
                "Catalogue service retrieval failed (error_type=%s)",
                type(exc).__name__,
            )
            raise RuntimeError("Failed to retrieve catalogue service") from None

    async def search_services(
        self,
        query: str,
        category: ServiceCategory | None = None,
        department_id: str | None = None,
        limit: int = 20,
        offset: int = 0,
        published_only: bool = True,
    ) -> tuple[list[GovernmentService], int]:
        """Use indexed normalized catalogue terms instead of scanning the collection."""
        query_terms = expand_search_terms(query)
        if not query_terms:
            return [], 0

        client = self._get_client()
        try:
            query_ref = client.collection(SERVICES_COLLECTION)
            if published_only:
                query_ref = self._where(query_ref, "is_published", "==", True)
            if category:
                query_ref = self._where(query_ref, "category", "==", category.value)
            if department_id:
                query_ref = self._where(query_ref, "department_id", "==", department_id)
            query_ref = self._where(query_ref, "search_keywords", "array_contains_any", query_terms)

            total = self._count(query_ref)
            paged_query = self._page_query(
                query_ref, id_field="service_id", limit=limit, offset=offset
            )
            services = [
                GovernmentService.model_validate(data)
                for doc in paged_query.stream()
                if (data := doc.to_dict())
            ]
            return services, total
        except Exception as exc:
            logger.error(
                "Catalogue service search failed (error_type=%s)",
                type(exc).__name__,
            )
            raise RuntimeError("Failed to search catalogue services") from None

    async def list_departments(
        self,
        limit: int = 20,
        offset: int = 0,
        active_only: bool = True,
    ) -> tuple[list[Department], int]:
        client = self._get_client()
        try:
            query = client.collection(DEPARTMENTS_COLLECTION)
            if active_only:
                query = self._where(query, "is_active", "==", True)

            total = self._count(query)
            paged_query = self._page_query(
                query, id_field="department_id", limit=limit, offset=offset
            )

            departments: list[Department] = []
            for doc in paged_query.stream():
                data = doc.to_dict()
                if data:
                    departments.append(Department.model_validate(data))
            return departments, total
        except Exception as exc:
            logger.error(
                "Catalogue department query failed (error_type=%s)",
                type(exc).__name__,
            )
            raise RuntimeError("Failed to query catalogue departments") from None

    async def get_department(self, department_id: str) -> Department | None:
        client = self._get_client()
        try:
            doc_ref = client.collection(DEPARTMENTS_COLLECTION).document(department_id)
            doc = doc_ref.get()
            if not doc.exists:
                return None
            data = doc.to_dict()
            return Department.model_validate(data) if data else None
        except Exception as exc:
            logger.error(
                "Catalogue department retrieval failed (error_type=%s)",
                type(exc).__name__,
            )
            raise RuntimeError("Failed to retrieve catalogue department") from None
