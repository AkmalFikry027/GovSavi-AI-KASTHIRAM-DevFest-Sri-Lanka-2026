"""Dependency injection helpers for Government Service Catalogue."""

from typing import Annotated

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.db import FirestoreClientProvider, get_firestore_provider
from app.modules.catalog.firestore_repository import FirestoreCatalogRepository
from app.modules.catalog.repository import CatalogRepository, InMemoryCatalogRepository
from app.modules.catalog.service import CatalogService


def build_catalog_repository(
    settings: Settings,
    firestore_provider: FirestoreClientProvider,
) -> CatalogRepository:
    """Choose the explicitly configured catalogue backend without opening a client."""
    if settings.catalog_storage_backend == "firestore":
        return FirestoreCatalogRepository(firestore_provider)
    return InMemoryCatalogRepository()


def get_catalog_repository(
    settings: Annotated[Settings, Depends(get_settings)],
    firestore_provider: Annotated[FirestoreClientProvider, Depends(get_firestore_provider)],
) -> CatalogRepository:
    """Return the repository selected by CATALOG_STORAGE_BACKEND."""
    return build_catalog_repository(settings, firestore_provider)


def get_catalog_service(
    repository: Annotated[CatalogRepository, Depends(get_catalog_repository)],
) -> CatalogService:
    """FastAPI dependency for CatalogService."""
    return CatalogService(repository=repository)
