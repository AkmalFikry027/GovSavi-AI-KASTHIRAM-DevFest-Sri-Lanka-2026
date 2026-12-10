"""Centralized router for version 1 of the GovSavi REST API."""

from fastapi import APIRouter

from app.api.v1.accounts import router as accounts_router
from app.api.v1.applications import router as applications_router
from app.api.v1.assistant import router as assistant_router
from app.api.v1.auth import router as auth_router
from app.api.v1.departments import router as departments_router
from app.api.v1.forms import router as forms_router
from app.api.v1.health import router as health_router
from app.api.v1.identity import router as identity_router
from app.api.v1.journeys import router as journeys_router
from app.api.v1.life_navigator import router as life_navigator_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.services import router as services_router
from app.api.v1.wallet import router as wallet_router
from app.modules.voice.router import router as voice_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(accounts_router)
api_router.include_router(forms_router)
api_router.include_router(applications_router)
api_router.include_router(auth_router)
api_router.include_router(identity_router)
api_router.include_router(departments_router)
api_router.include_router(services_router)
api_router.include_router(journeys_router)
api_router.include_router(life_navigator_router)
api_router.include_router(assistant_router)
api_router.include_router(wallet_router)
api_router.include_router(notifications_router)
api_router.include_router(voice_router)
