"""Application draft repository and service dependencies."""

from typing import Annotated

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.db.firestore import FirestoreClientProvider, get_firestore_provider
from app.modules.applications.firestore_repository import FirestoreApplicationDraftRepository
from app.modules.applications.repository import (
    ApplicationDraftRepository,
    InMemoryApplicationDraftRepository,
)
from app.modules.applications.service import ApplicationDraftService
from app.modules.forms.service import FormService

_memory_drafts = InMemoryApplicationDraftRepository()


def get_application_draft_repository(
    settings: Annotated[Settings, Depends(get_settings)],
    provider: Annotated[FirestoreClientProvider, Depends(get_firestore_provider)],
) -> ApplicationDraftRepository:
    if settings.app_env == "production" or settings.draft_storage_backend == "firestore":
        return FirestoreApplicationDraftRepository(provider)
    return _memory_drafts


def get_application_draft_service(
    repository: Annotated[ApplicationDraftRepository, Depends(get_application_draft_repository)],
    forms: Annotated[FormService, Depends(lambda: FormService())],
) -> ApplicationDraftService:
    return ApplicationDraftService(repository, forms)
