"""API endpoints for Government Service Catalogue discovery and inspection.

Routes:
- GET /api/v1/services (List services with filters and pagination)
- GET /api/v1/services/search (Search services by keywords or text - registered before
  /{service_id})
- GET /api/v1/services/{service_id} (Retrieve detailed service specification)
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.core.security.authorization import Permission
from app.modules.catalog.models import ServiceCategory
from app.modules.catalog.schemas import (
    ServiceDetailResponse,
    ServiceListResponse,
    ServiceSearchResponse,
)
from app.modules.catalog.service import CatalogService
from app.shared.dependencies.authorization import require_permission
from app.shared.dependencies.catalog import get_catalog_service
from app.shared.dependencies.rate_limiting import rate_limit

router = APIRouter(
    prefix="/services",
    tags=["Government Service Catalogue"],
    dependencies=[
        Depends(require_permission(Permission.PUBLIC_SERVICE_DISCOVERY)),
        Depends(rate_limit("catalogue", "public")),
    ],
)


@router.get(
    "",
    response_model=ServiceListResponse,
    summary="List government services",
    description="Retrieve a paginated list of public, published government services.",
)
async def list_services(
    response: Response,
    service: Annotated[CatalogService, Depends(get_catalog_service)],
    category: Annotated[
        ServiceCategory | None,
        Query(description="Filter by service category"),
    ] = None,
    department_id: Annotated[
        str | None,
        Query(description="Filter by administering department ID"),
    ] = None,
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
) -> ServiceListResponse:
    response.headers["Cache-Control"] = "public, max-age=300, stale-while-revalidate=60"
    response.headers["Vary"] = "Accept-Language"
    return await service.list_services(
        category=category,
        department_id=department_id,
        lang=lang,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/search",
    response_model=ServiceSearchResponse,
    summary="Search government services",
    description=(
        "Search published services by keyword or phrase in Sinhala, Tamil, or English. "
        "Registered before /{service_id} to ensure correct URL resolution."
    ),
)
async def search_services(
    q: Annotated[
        str,
        Query(min_length=1, max_length=100, description="Search query string"),
    ],
    service: Annotated[CatalogService, Depends(get_catalog_service)],
    response: Response,
    category: Annotated[
        ServiceCategory | None,
        Query(description="Optional category filter"),
    ] = None,
    department_id: Annotated[
        str | None,
        Query(description="Optional department filter"),
    ] = None,
    lang: Annotated[
        str,
        Query(description="Preferred language code: 'en', 'si', or 'ta'"),
    ] = "en",
    limit: Annotated[
        int,
        Query(ge=1, le=50, description="Maximum number of results to return (1-50)"),
    ] = 20,
    offset: Annotated[
        int,
        Query(ge=0, description="Offset index for pagination"),
    ] = 0,
) -> ServiceSearchResponse:
    response.headers["Cache-Control"] = "public, max-age=60"
    response.headers["Vary"] = "Accept-Language"
    return await service.search_services(
        query=q,
        category=category,
        department_id=department_id,
        lang=lang,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{service_id}",
    response_model=ServiceDetailResponse,
    summary="Get government service details",
    description=(
        "Retrieve full details for a specific published service, including eligibility "
        "criteria, document requirements, and fee structure."
    ),
)
async def get_service(
    service_id: str,
    response: Response,
    service: Annotated[CatalogService, Depends(get_catalog_service)],
    lang: Annotated[
        str,
        Query(description="Preferred language code: 'en', 'si', or 'ta'"),
    ] = "en",
) -> ServiceDetailResponse:
    response.headers["Cache-Control"] = "public, max-age=300, stale-while-revalidate=60"
    response.headers["Vary"] = "Accept-Language"
    result = await service.get_service(service_id=service_id, lang=lang)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Service '{service_id}' was not found or is not published.",
        )
    return result
