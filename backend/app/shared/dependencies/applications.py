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
from app.modules.applications.review import ApplicationReviewService
from app.modules.applications.service import ApplicationDraftService
from app.modules.catalog.service import CatalogService
from app.modules.documents.service import DocumentAssistanceService
from app.modules.forms.service import FormService
from app.modules.submission.service import SimulatedSubmissionService
from app.shared.dependencies.catalog import get_catalog_service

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


def get_document_assistance_service(
    drafts: Annotated[ApplicationDraftService, Depends(get_application_draft_service)],
    repository: Annotated[ApplicationDraftRepository, Depends(get_application_draft_repository)],
    forms: Annotated[FormService, Depends(lambda: FormService())],
    catalogue: Annotated[CatalogService, Depends(get_catalog_service)],
) -> DocumentAssistanceService:
    return DocumentAssistanceService(drafts, repository, forms, catalogue)


def get_application_review_service(
    drafts: Annotated[ApplicationDraftService, Depends(get_application_draft_service)],
    repository: Annotated[ApplicationDraftRepository, Depends(get_application_draft_repository)],
    forms: Annotated[FormService, Depends(lambda: FormService())],
    documents: Annotated[DocumentAssistanceService, Depends(get_document_assistance_service)],
) -> ApplicationReviewService:
    return ApplicationReviewService(drafts, repository, forms, documents)


def get_simulated_submission_service(
    repository: Annotated[ApplicationDraftRepository, Depends(get_application_draft_repository)],
    reviews: Annotated[ApplicationReviewService, Depends(get_application_review_service)],
    forms: Annotated[FormService, Depends(lambda: FormService())],
) -> SimulatedSubmissionService:
    return SimulatedSubmissionService(repository, reviews, forms)
