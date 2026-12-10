"""Life Navigator dependency construction."""

from typing import Annotated

from fastapi import Depends

from app.modules.catalog.repository import CatalogRepository
from app.modules.life_navigator.service import LifeNavigatorService
from app.shared.dependencies.catalog import get_catalog_repository


def get_life_navigator_service(
    repository: Annotated[CatalogRepository, Depends(get_catalog_repository)],
) -> LifeNavigatorService:
    return LifeNavigatorService(repository)
