"""Dependency construction for public, bounded GovAI assistance."""

from typing import Annotated

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.core.security.authorization import AuthorizationPolicy
from app.core.security.safety_policy import SafetyPolicy, get_safety_policy
from app.db.firestore import FirestoreClientProvider, get_firestore_provider
from app.integrations.gemini.provider import GeminiProvider, get_gemini_provider
from app.modules.assistant.provider import GeminiGenerationProvider
from app.modules.assistant.service import AssistantService
from app.modules.catalog.repository import CatalogRepository
from app.modules.knowledge.catalog_adapter import CatalogueAdapter
from app.modules.knowledge.firestore_repository import FirestoreKnowledgeRepository
from app.modules.knowledge.repository import KnowledgeRepository
from app.modules.knowledge.retrieval import MultilingualRetrievalEngine
from app.modules.knowledge.review_registry import FirestoreReviewRegistry, ReviewRegistry
from app.shared.dependencies.catalog import get_catalog_repository


def get_assistant_knowledge_repository(
    firestore: Annotated[FirestoreClientProvider, Depends(get_firestore_provider)],
) -> KnowledgeRepository:
    """Use the configured reviewed knowledge store without synthetic fallback."""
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
    """Assemble the existing trust-filtered retrieval and generation components."""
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
        catalogue=catalogue,
        review_registry=reviews,
        provider=GeminiGenerationProvider(settings, gemini),
    )
