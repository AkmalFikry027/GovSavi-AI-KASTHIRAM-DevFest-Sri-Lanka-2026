"""Bounded read contracts and deterministic in-memory knowledge repository."""

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from pydantic import Field

from app.modules.knowledge.enums import PublicationState, RetrievalMode, SourceClassification
from app.modules.knowledge.models import Identifier, KnowledgeDocument
from app.shared.schemas.domain import DomainModel, SupportedLanguage

MAX_KNOWLEDGE_CANDIDATES = 100


class KnowledgeCandidateQuery(DomainModel):
    """Server-bounded filters; callers cannot request draft records by default."""

    retrieval_mode: RetrievalMode
    language: SupportedLanguage | None = None
    service_id: Identifier | None = None
    department_id: Identifier | None = None
    publication_state: PublicationState = PublicationState.PUBLISHED
    candidate_limit: int = Field(
        default=MAX_KNOWLEDGE_CANDIDATES, ge=1, le=MAX_KNOWLEDGE_CANDIDATES
    )

    @property
    def classification(self) -> SourceClassification:
        if self.retrieval_mode is RetrievalMode.SYNTHETIC_DEMO:
            return SourceClassification.SYNTHETIC_DEMO
        return SourceClassification.VERIFIED_OFFICIAL


@runtime_checkable
class KnowledgeRepository(Protocol):
    """Read-only bounded repository interface for versioned knowledge records."""

    def get_by_id(self, knowledge_id: str) -> KnowledgeDocument | None: ...

    def list_by_service(
        self,
        service_id: str,
        *,
        retrieval_mode: RetrievalMode = RetrievalMode.FACTUAL,
        language: SupportedLanguage | None = None,
        publication_state: PublicationState = PublicationState.PUBLISHED,
        limit: int = 20,
    ) -> list[KnowledgeDocument]: ...

    def list_by_department(
        self,
        department_id: str,
        *,
        retrieval_mode: RetrievalMode = RetrievalMode.FACTUAL,
        language: SupportedLanguage | None = None,
        publication_state: PublicationState = PublicationState.PUBLISHED,
        limit: int = 20,
    ) -> list[KnowledgeDocument]: ...

    def list_candidates(self, query: KnowledgeCandidateQuery) -> list[KnowledgeDocument]: ...


class InMemoryKnowledgeRepository:
    """Validated immutable snapshot for deterministic tests and isolated demos."""

    def __init__(self, documents: Sequence[KnowledgeDocument] = ()) -> None:
        records: dict[str, KnowledgeDocument] = {}
        for item in documents:
            document = KnowledgeDocument.model_validate(item.model_dump(mode="python"))
            if document.knowledge_id in records:
                raise ValueError("Knowledge identifiers must be unique")
            records[document.knowledge_id] = document
        self._documents = records

    def get_by_id(self, knowledge_id: str) -> KnowledgeDocument | None:
        return self._documents.get(knowledge_id)

    def list_by_service(
        self,
        service_id: str,
        *,
        retrieval_mode: RetrievalMode = RetrievalMode.FACTUAL,
        language: SupportedLanguage | None = None,
        publication_state: PublicationState = PublicationState.PUBLISHED,
        limit: int = 20,
    ) -> list[KnowledgeDocument]:
        return self._filtered(
            KnowledgeCandidateQuery(
                retrieval_mode=retrieval_mode,
                service_id=service_id,
                language=language,
                publication_state=publication_state,
                candidate_limit=limit,
            ),
        )

    def list_by_department(
        self,
        department_id: str,
        *,
        retrieval_mode: RetrievalMode = RetrievalMode.FACTUAL,
        language: SupportedLanguage | None = None,
        publication_state: PublicationState = PublicationState.PUBLISHED,
        limit: int = 20,
    ) -> list[KnowledgeDocument]:
        return self._filtered(
            KnowledgeCandidateQuery(
                retrieval_mode=retrieval_mode,
                department_id=department_id,
                language=language,
                publication_state=publication_state,
                candidate_limit=limit,
            ),
        )

    def list_candidates(self, query: KnowledgeCandidateQuery) -> list[KnowledgeDocument]:
        return self._filtered(query)

    def _filtered(self, query: KnowledgeCandidateQuery) -> list[KnowledgeDocument]:
        items = [
            document
            for document in self._documents.values()
            if document.publication.state is query.publication_state
            and document.classification is query.classification
            and (
                query.service_id is None
                or (
                    document.catalogue_reference is not None
                    and document.catalogue_reference.service_id == query.service_id
                )
            )
            and (
                query.department_id is None
                or document.responsible_department_id == query.department_id
            )
            and (
                query.language is None
                or any(segment.language is query.language for segment in document.segments)
            )
        ]
        items.sort(key=lambda document: document.knowledge_id)
        return items[: query.candidate_limit]
