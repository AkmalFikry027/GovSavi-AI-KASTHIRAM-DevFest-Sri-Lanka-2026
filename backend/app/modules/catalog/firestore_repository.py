"""Firestore repository adapter for Government Service Catalogue.

Uses the project's FirestoreClientProvider abstraction to store and query
services and departments in Cloud Firestore collections:
- `government_services`
- `government_departments`
"""

import logging
from typing import Any

from app.modules.catalog.models import (
    Department,
    GovernmentService,
    ServiceCategory,
)
from app.modules.catalog.repository import CatalogRepository
from app.db.firestore import FirestoreClientProvider

logger = logging.getLogger(__name__)

SERVICES_COLLECTION = "government_services"
DEPARTMENTS_COLLECTION = "government_departments"


class FirestoreCatalogRepository(CatalogRepository):
    """Cloud Firestore implementation of CatalogRepository."""

    def __init__(self, provider: FirestoreClientProvider) -> None:
        self._provider = provider

    def _get_client(self) -> Any:
        try:
            return self._provider.get_client()
        except Exception as exc:
            logger.error("Failed to acquire Firestore client: %s", exc)
            raise RuntimeError("Database connection unavailable") from exc

    async def list_services(
        self,
        category: ServiceCategory | None = None,
        department_id: str | None = None,
        limit: int = 20,
        offset: int = 0,
        published_only: bool = True,
    ) -> tuple[list[GovernmentService], int]:
        client = self._get_client()
        query = client.collection(SERVICES_COLLECTION)

        if published_only:
            query = query.where("is_published", "==", True)
        if category:
            query = query.where("category", "==", category.value)
        if department_id:
            query = query.where("department_id", "==", department_id)

        try:
            # Firestore queries return documents; order by service_id for consistency
            docs = list(query.stream())
            total = len(docs)
            paged_docs = docs[offset : offset + limit]

            services: list[GovernmentService] = []
            for doc in paged_docs:
                data = doc.to_dict()
                if data:
                    services.append(GovernmentService.model_validate(data))
            return services, total
        except Exception as exc:
            logger.error("Error querying Firestore services: %s", exc)
            raise RuntimeError("Failed to query catalogue services") from exc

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
            logger.error("Error retrieving Firestore service %s: %s", service_id, exc)
            raise RuntimeError(f"Failed to retrieve service {service_id}") from exc

    async def search_services(
        self,
        query: str,
        category: ServiceCategory | None = None,
        department_id: str | None = None,
        limit: int = 20,
        offset: int = 0,
        published_only: bool = True,
    ) -> tuple[list[GovernmentService], int]:
        """Search services using keyword matching across cached or streamed records.

        Note: Cloud Firestore lacks native arbitrary full-text search. We filter candidates
        matching keyword tokens or text matches across multilingual fields in Python.
        """
        # Retrieve candidate services with base filters
        candidates, _ = await self.list_services(
            category=category,
            department_id=department_id,
            limit=100,  # Bounded retrieval for in-memory token matching
            offset=0,
            published_only=published_only,
        )

        query_terms = [t.strip().lower() for t in query.split() if t.strip()]
        if not query_terms:
            return [], 0

        matched: list[GovernmentService] = []
        for srv in candidates:
            haystack: list[str] = [
                srv.service_id.lower(),
                srv.title.en.lower(),
                (srv.title.si or "").lower(),
                (srv.title.ta or "").lower(),
                srv.description.en.lower(),
                (srv.description.si or "").lower(),
                (srv.description.ta or "").lower(),
            ]
            haystack.extend(k.lower() for k in srv.search_keywords)

            if any(term in text for term in query_terms for text in haystack):
                matched.append(srv)

        total = len(matched)
        return matched[offset : offset + limit], total

    async def list_departments(
        self,
        limit: int = 20,
        offset: int = 0,
        active_only: bool = True,
    ) -> tuple[list[Department], int]:
        client = self._get_client()
        query = client.collection(DEPARTMENTS_COLLECTION)

        if active_only:
            query = query.where("is_active", "==", True)

        try:
            docs = list(query.stream())
            total = len(docs)
            paged_docs = docs[offset : offset + limit]

            departments: list[Department] = []
            for doc in paged_docs:
                data = doc.to_dict()
                if data:
                    departments.append(Department.model_validate(data))
            return departments, total
        except Exception as exc:
            logger.error("Error querying Firestore departments: %s", exc)
            raise RuntimeError("Failed to query catalogue departments") from exc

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
            logger.error("Error retrieving Firestore department %s: %s", department_id, exc)
            raise RuntimeError(f"Failed to retrieve department {department_id}") from exc
