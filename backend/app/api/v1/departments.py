"""API endpoints for Government Departments discovery.

Routes:
- GET /api/v1/departments (List active departments with pagination and language selection)
- GET /api/v1/departments/{department_id} (Retrieve public department profile)
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.security.authorization import Permission
from app.modules.catalog.schemas import (
    DepartmentListResponse,
    DepartmentResponse,
)
from app.modules.catalog.service import CatalogService
from app.shared.dependencies.authorization import require_permission
from app.shared.dependencies.catalog import get_catalog_service
from app.shared.dependencies.rate_limiting import rate_limit

router = APIRouter(
    prefix="/departments",
    tags=["Government Departments"],
    dependencies=[
        Depends(require_permission(Permission.PUBLIC_SERVICE_DISCOVERY)),
        Depends(rate_limit("catalogue", "public")),
    ],
)


@router.get(
    "",
    response_model=DepartmentListResponse,
    summary="List government departments",
    description="Retrieve a paginated list of public, active government departments.",
)
async def list_departments(
    service: Annotated[CatalogService, Depends(get_catalog_service)],
    lang: Annotated[
        str,
        Query(description="Preferred language code: 'en' (English), 'si' (Sinhala), 'ta' (Tamil)"),
    ] = "en",
    limit: Annotated[
        int,
        Query(ge=1, le=50, description="Maximum number of items to return (1-50)"),
    ] = 20,
    offset: Annotated[
        int,
        Query(ge=0, description="Offset index for pagination"),
    ] = 0,
) -> DepartmentListResponse:
    return await service.list_departments(
        lang=lang,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{department_id}",
    response_model=DepartmentResponse,
    summary="Get government department details",
    description=(
        "Retrieve public profile and contact metadata for a specific government department."
    ),
)
async def get_department(
    department_id: str,
    service: Annotated[CatalogService, Depends(get_catalog_service)],
    lang: Annotated[
        str,
        Query(description="Preferred language code: 'en', 'si', or 'ta'"),
    ] = "en",
) -> DepartmentResponse:
    result = await service.get_department(department_id=department_id, lang=lang)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Department '{department_id}' was not found or is inactive.",
        )
    return result
