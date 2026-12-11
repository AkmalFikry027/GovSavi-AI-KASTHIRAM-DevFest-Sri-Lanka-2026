"""Read-only bounded Firestore adapter for versioned knowledge documents."""

from collections.abc import Mapping
from typing import Any

from pydantic import ValidationError

from app.db.firestore import FirestoreClientProvider
from app.modules.knowledge.enums import PublicationState, RetrievalMode
from app.modules.knowledge.models import KnowledgeDocument
from app.modules.knowledge.repository import (
    MAX_KNOWLEDGE_CANDIDATES,
    KnowledgeCandidateQuery,
)
from app.shared.schemas.domain import SupportedLanguage

KNOWLEDGE_COLLECTION = "knowledge_documents"


class KnowledgeRepositoryUnavailableError(RuntimeError):
    """Safe repository error without Firestore exception details or record contents."""

    def __init__(self) -> None:
        super().__init__("Knowledge repository is unavailable")


class FirestoreKnowledgeRepository:
    """Read-only Firestore implementation; constructing it does not acquire a client."""

    def __init__(self, provider: FirestoreClientProvider) -> None:
        self._provider = provider

    def get_by_id(self, knowledge_id: str) -> KnowledgeDocument | None:
        try:
            snapshot = (
                self._provider.get_client()
                .collection(KNOWLEDGE_COLLECTION)
                .document(knowledge_id)
                .get()
            )
            if not snapshot.exists:
                return None
            return _decode(snapshot)
        except KnowledgeRepositoryUnavailableError:
            raise
        except Exception:
            raise KnowledgeRepositoryUnavailableError() from None

    def list_by_service(
        self,
        service_id: str,
        *,
        retrieval_mode: RetrievalMode = RetrievalMode.FACTUAL,
        language: SupportedLanguage | None = None,
        publication_state: PublicationState = PublicationState.PUBLISHED,
        limit: int = 20,
    ) -> list[KnowledgeDocument]:
        query = KnowledgeCandidateQuery(
            retrieval_mode=retrieval_mode,
            service_id=service_id,
            language=language,
            publication_state=publication_state,
            candidate_limit=limit,
        )
        return self.list_candidates(query)

    def list_by_department(
        self,
        department_id: str,
        *,
        retrieval_mode: RetrievalMode = RetrievalMode.FACTUAL,
        language: SupportedLanguage | None = None,
        publication_state: PublicationState = PublicationState.PUBLISHED,
        limit: int = 20,
    ) -> list[KnowledgeDocument]:
        query = KnowledgeCandidateQuery(
            retrieval_mode=retrieval_mode,
            department_id=department_id,
            language=language,
            publication_state=publication_state,
            candidate_limit=limit,
        )
        return self.list_candidates(query)

    def list_candidates(self, filters: KnowledgeCandidateQuery) -> list[KnowledgeDocument]:
        if filters.candidate_limit > MAX_KNOWLEDGE_CANDIDATES:
            raise ValueError("Candidate limit exceeds the repository bound")
        try:
            query: Any = self._provider.get_client().collection(KNOWLEDGE_COLLECTION)
            query = query.where("publication.state", "==", filters.publication_state.value)
            query = query.where("classification", "==", filters.classification.value)
            if filters.service_id is not None:
                query = query.where("catalogue_reference.service_id", "==", filters.service_id)
            if filters.department_id is not None:
                query = query.where("responsible_department_id", "==", filters.department_id)
            snapshots = query.order_by("knowledge_id").limit(filters.candidate_limit).stream()
            records: list[KnowledgeDocument] = []
            for snapshot in snapshots:
                document = _decode(snapshot)
                if document is not None and (
                    filters.language is None
                    or any(segment.language is filters.language for segment in document.segments)
                ):
                    records.append(document)
            records.sort(key=lambda document: document.knowledge_id)
            return records[: filters.candidate_limit]
        except KnowledgeRepositoryUnavailableError:
            raise
        except Exception:
            raise KnowledgeRepositoryUnavailableError() from None


def _decode(snapshot: Any) -> KnowledgeDocument | None:
    """Decode one row; malformed records are excluded without leaking payloads."""
    try:
        data = snapshot.to_dict()
        if not isinstance(data, Mapping):
            return None
        document = KnowledgeDocument.model_validate(data)
        if document.knowledge_id != snapshot.id:
            return None
        return document
    except (AttributeError, TypeError, ValueError, ValidationError):
        return None
