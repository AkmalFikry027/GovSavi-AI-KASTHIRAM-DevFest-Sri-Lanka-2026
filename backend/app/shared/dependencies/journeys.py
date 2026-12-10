"""Journey preview dependency construction."""

from typing import Annotated

from fastapi import Depends

from app.modules.catalog.service import CatalogService
from app.modules.journeys.service import JourneyPreviewService
from app.shared.dependencies.catalog import get_catalog_service


def get_journey_preview_service(
    catalogue: Annotated[CatalogService, Depends(get_catalog_service)],
) -> JourneyPreviewService:
    return JourneyPreviewService(catalogue)
