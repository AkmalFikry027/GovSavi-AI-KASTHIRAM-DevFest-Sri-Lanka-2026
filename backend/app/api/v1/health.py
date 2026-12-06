"""Health check endpoint for application liveness verification."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.metadata import APP_VERSION, SERVICE_NAME

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Typed liveness response returned by the API health endpoint."""

    status: Literal["ok"]
    service: str
    version: str


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="API liveness check",
    description="Verify that the GovSavi FastAPI application process is running.",
)
def get_health() -> HealthResponse:
    """Return basic application liveness metadata without checking external services."""
    return HealthResponse(
        status="ok",
        service=SERVICE_NAME,
        version=APP_VERSION,
    )
