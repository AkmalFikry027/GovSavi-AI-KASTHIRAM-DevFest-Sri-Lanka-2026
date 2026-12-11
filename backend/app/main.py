"""FastAPI application entry point and factory for the GovSavi backend."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from hashlib import sha256

from fastapi import FastAPI

from app.api.v1.router import api_router as api_v1_router
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.security.rate_limiting import ApiRateLimiter
from app.db import FirestoreClientProvider
from app.integrations.firebase import FirebaseAppProvider
from app.integrations.gemini import GeminiProvider
from app.middleware import RequestCorrelationMiddleware
from app.middleware.voice_body_limit import VoiceBodyLimitMiddleware
from app.modules.assistant.usage_quota import AssistantUsageQuota


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure an independent GovSavi FastAPI application instance."""
    if settings is None:
        settings = get_settings()
    logger_signature = "\0".join((settings.app_name, settings.app_env, settings.log_level))
    logger_name = f"govsavi.app.{sha256(logger_signature.encode('utf-8')).hexdigest()[:16]}"
    logger = configure_logging(settings, logger_name=logger_name)
    firebase_provider = FirebaseAppProvider(settings)
    firestore_provider = FirestoreClientProvider(settings)
    gemini_provider = GeminiProvider(settings)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            try:
                application.state.firestore_provider.close()
            finally:
                application.state.gemini_provider.close()

    application = FastAPI(
        title=settings.app_title,
        description=settings.app_description,
        version=settings.app_version,
        debug=settings.app_debug,
        lifespan=lifespan,
    )
    application.state.settings = settings
    application.state.logger = logger
    application.state.firebase_provider = firebase_provider
    application.state.firestore_provider = firestore_provider
    application.state.gemini_provider = gemini_provider
    application.state.assistant_usage_quota = AssistantUsageQuota(settings)
    application.state.api_rate_limiter = ApiRateLimiter(settings, firestore_provider)
    application.dependency_overrides[get_settings] = lambda: settings
    application.add_middleware(VoiceBodyLimitMiddleware, settings=settings)
    application.add_middleware(RequestCorrelationMiddleware, logger=logger)
    register_exception_handlers(application)
    application.include_router(api_v1_router, prefix=settings.api_v1_prefix)
    return application


app = create_app()
