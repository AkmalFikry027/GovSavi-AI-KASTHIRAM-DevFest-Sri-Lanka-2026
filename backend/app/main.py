"""FastAPI application entry point and factory for the GovSavi backend."""

from fastapi import FastAPI

from app.api.v1.router import api_router as api_v1_router
from app.metadata import API_V1_PREFIX, APP_DESCRIPTION, APP_TITLE, APP_VERSION


def create_app() -> FastAPI:
    """Create and configure an independent GovSavi FastAPI application instance."""
    application = FastAPI(
        title=APP_TITLE,
        description=APP_DESCRIPTION,
        version=APP_VERSION,
    )
    application.include_router(api_v1_router, prefix=API_V1_PREFIX)
    return application


app = create_app()
