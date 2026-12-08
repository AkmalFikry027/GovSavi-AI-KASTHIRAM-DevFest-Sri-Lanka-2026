"""Dependency injection helpers for Government Service Catalogue."""

from functools import lru_cache

from app.modules.catalog.repository import CatalogRepository, InMemoryCatalogRepository
from app.modules.catalog.service import CatalogService


@lru_cache
def get_catalog_repository() -> CatalogRepository:
    """Returns singleton instance of CatalogRepository.

    Defaults to InMemoryCatalogRepository pre-populated with synthetic demonstration
    fixtures, allowing standalone verification without Firestore credentials.
    In environments with Firestore credentials, this can be swapped or overridden
    with FirestoreCatalogRepository.
    """
    return InMemoryCatalogRepository()


def get_catalog_service() -> CatalogService:
    """FastAPI dependency for CatalogService."""
    repo = get_catalog_repository()
    return CatalogService(repository=repo)
