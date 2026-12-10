"""Dependency construction for public, bounded GovAI assistance."""

from typing import Annotated

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.core.security.authorization import AuthorizationPolicy
from app.core.security.safety_policy import SafetyPolicy, get_safety_policy
from app.db import FirestoreClientProvider, get_firestore_provider
from app.integrations.gemini import GeminiProvider, get_gemini_provider
from app.modules.assistant.provider import GeminiGenerationProvider
from app.modules.assistant.service import AssistantService
from app.modules.catalog.repository import CatalogRepository
from app.modules.knowledge.catalog_adapter import CatalogueAdapter
from app.modules.knowledge.firestore_repository import FirestoreKnowledgeRepository
from app.modules.knowledge.fixtures import get_demo_knowledge_documents
from app.modules.knowledge.repository import InMemoryKnowledgeRepository, KnowledgeRepository
from app.modules.knowledge.retrieval import MultilingualRetrievalEngine
from app.modules.knowledge.review_registry import FirestoreReviewRegistry, ReviewRegistry
from app.shared.dependencies.catalog import get_catalog_repository


def get_assistant_knowledge_repository(
    settings: Annotated[Settings, Depends(get_settings)],
    firestore: Annotated[FirestoreClientProvider, Depends(get_firestore_provider)],
) -> KnowledgeRepository:
    """Use only explicit demo fixtures in demo mode; never fall back after a store failure."""
    if settings.ai_synthetic_demo_enabled:
        return InMemoryKnowledgeRepository(get_demo_knowledge_documents())
    return FirestoreKnowledgeRepository(firestore)


def get_assistant_review_registry(
    firestore: Annotated[FirestoreClientProvider, Depends(get_firestore_provider)],
) -> ReviewRegistry:
    return FirestoreReviewRegistry(firestore)


def get_assistant_service(
    settings: Annotated[Settings, Depends(get_settings)],
    safety: Annotated[SafetyPolicy, Depends(get_safety_policy)],
    knowledge: Annotated[KnowledgeRepository, Depends(get_assistant_knowledge_repository)],
    reviews: Annotated[ReviewRegistry, Depends(get_assistant_review_registry)],
    catalogue: Annotated[CatalogRepository, Depends(get_catalog_repository)],
    gemini: Annotated[GeminiProvider, Depends(get_gemini_provider)],
) -> AssistantService:
    """Assemble the existing retrieval and orchestration components per request."""
    retrieval = MultilingualRetrievalEngine(
        repository=knowledge,
        review_registry=reviews,
        safety_policy=safety,
        catalogue_adapter=CatalogueAdapter(catalogue, safety),
    )
    return AssistantService(
        settings=settings,
        safety_policy=safety,
        authorization_policy=AuthorizationPolicy(safety),
        retrieval=retrieval,
        repository=knowledge,
        review_registry=reviews,
        provider=GeminiGenerationProvider(settings, gemini),
    )
