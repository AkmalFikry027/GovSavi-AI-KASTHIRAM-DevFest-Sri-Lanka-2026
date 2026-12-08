"""Repository interface and in-memory implementation for the Government Service Catalogue.

Provides clean abstraction over storage (Firestore or in-memory) for services and departments.
"""

from typing import Protocol, runtime_checkable

from app.modules.catalog.fixtures import get_demo_departments, get_demo_services
from app.modules.catalog.models import Department, GovernmentService, ServiceCategory


@runtime_checkable
class CatalogRepository(Protocol):
    """Protocol defining storage operations for government services and departments."""

    async def list_services(
        self,
        category: ServiceCategory | None = None,
        department_id: str | None = None,
        limit: int = 20,
        offset: int = 0,
        published_only: bool = True,
    ) -> tuple[list[GovernmentService], int]:
        """List services with optional category/department filters and pagination."""
        ...

    async def get_service(self, service_id: str) -> GovernmentService | None:
        """Retrieve a single service by ID."""
        ...

    async def search_services(
        self,
        query: str,
        category: ServiceCategory | None = None,
        department_id: str | None = None,
        limit: int = 20,
        offset: int = 0,
        published_only: bool = True,
    ) -> tuple[list[GovernmentService], int]:
        """Search services matching query terms across multilingual fields and keywords."""
        ...

    async def list_departments(
        self,
        limit: int = 20,
        offset: int = 0,
        active_only: bool = True,
    ) -> tuple[list[Department], int]:
        """List government departments with pagination."""
        ...

    async def get_department(self, department_id: str) -> Department | None:
        """Retrieve a single department by ID."""
        ...


class InMemoryCatalogRepository:
    """In-memory catalog repository initialized with synthetic fixtures.

    Safe for unit tests, local development, and fallback when Firestore is unavailable.
    """

    def __init__(
        self,
        services: list[GovernmentService] | None = None,
        departments: list[Department] | None = None,
    ) -> None:
        self._departments: dict[str, Department] = {
            d.department_id: d
            for d in (departments if departments is not None else get_demo_departments())
        }
        self._services: dict[str, GovernmentService] = {
            s.service_id: s for s in (services if services is not None else get_demo_services())
        }

    async def list_services(
        self,
        category: ServiceCategory | None = None,
        department_id: str | None = None,
        limit: int = 20,
        offset: int = 0,
        published_only: bool = True,
    ) -> tuple[list[GovernmentService], int]:
        items = list(self._services.values())
        if published_only:
            items = [s for s in items if s.is_published]
        if category:
            items = [s for s in items if s.category == category]
        if department_id:
            items = [s for s in items if s.department_id == department_id]

        # Sort predictably by service_id
        items.sort(key=lambda s: s.service_id)
        total = len(items)
        paginated = items[offset : offset + limit]
        return paginated, total

    async def get_service(self, service_id: str) -> GovernmentService | None:
        return self._services.get(service_id)

    async def search_services(
        self,
        query: str,
        category: ServiceCategory | None = None,
        department_id: str | None = None,
        limit: int = 20,
        offset: int = 0,
        published_only: bool = True,
    ) -> tuple[list[GovernmentService], int]:
        query_terms = [t.strip().lower() for t in query.split() if t.strip()]
        if not query_terms:
            return [], 0

        candidates = list(self._services.values())
        if published_only:
            candidates = [s for s in candidates if s.is_published]
        if category:
            candidates = [s for s in candidates if s.category == category]
        if department_id:
            candidates = [s for s in candidates if s.department_id == department_id]

        matched: list[GovernmentService] = []
        for srv in candidates:
            # Build search haystack across all multilingual texts and keywords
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

            # Check if any query term matches any part of the haystack
            if any(term in text for term in query_terms for text in haystack):
                matched.append(srv)

        matched.sort(key=lambda s: s.service_id)
        total = len(matched)
        return matched[offset : offset + limit], total

    async def list_departments(
        self,
        limit: int = 20,
        offset: int = 0,
        active_only: bool = True,
    ) -> tuple[list[Department], int]:
        items = list(self._departments.values())
        if active_only:
            items = [d for d in items if d.is_active]

        items.sort(key=lambda d: d.department_id)
        total = len(items)
        return items[offset : offset + limit], total

    async def get_department(self, department_id: str) -> Department | None:
        return self._departments.get(department_id)
