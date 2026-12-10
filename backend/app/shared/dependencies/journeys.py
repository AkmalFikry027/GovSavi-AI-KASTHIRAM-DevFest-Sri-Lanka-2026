"""Journey preview dependency construction."""

from typing import Annotated

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.db.firestore import FirestoreClientProvider, get_firestore_provider
from app.modules.catalog.service import CatalogService
from app.modules.journeys.firestore_repository import FirestoreSavedJourneyRepository
from app.modules.journeys.repository import InMemorySavedJourneyRepository, SavedJourneyRepository
from app.modules.journeys.service import JourneyPreviewService
from app.shared.dependencies.catalog import get_catalog_service

_memory_saved_journeys = InMemorySavedJourneyRepository()


def get_journey_preview_service(
    catalogue: Annotated[CatalogService, Depends(get_catalog_service)],
) -> JourneyPreviewService:
    return JourneyPreviewService(catalogue)


def get_saved_journey_repository(
    settings: Annotated[Settings, Depends(get_settings)],
    provider: Annotated[FirestoreClientProvider, Depends(get_firestore_provider)],
) -> SavedJourneyRepository:
    if settings.app_env == "production" or settings.journey_storage_backend == "firestore":
        return FirestoreSavedJourneyRepository(provider)
    return _memory_saved_journeys
