"""Knowledge repository and Firestore adapter tests using isolated doubles."""

from collections.abc import Mapping
from typing import Any

import pytest
from pydantic import ValidationError

from app.modules.knowledge.enums import PublicationState, RetrievalMode
from app.modules.knowledge.firestore_repository import (
    KNOWLEDGE_COLLECTION,
    FirestoreKnowledgeRepository,
    KnowledgeRepositoryUnavailableError,
)
from app.modules.knowledge.fixtures import get_demo_knowledge_documents
from app.modules.knowledge.models import KnowledgeDocument
from app.modules.knowledge.repository import (
    InMemoryKnowledgeRepository,
    KnowledgeCandidateQuery,
)
from app.shared.schemas.domain import SupportedLanguage


class _Snapshot:
    def __init__(self, document_id: str, data: Mapping[str, object] | None) -> None:
        self.id = document_id
        self._data = data
        self.exists = data is not None

    def to_dict(self) -> Mapping[str, object] | None:
        return self._data


class _Query:
    def __init__(self, rows: list[_Snapshot], calls: list[tuple[Any, ...]]) -> None:
        self._rows = rows
        self._calls = calls
        self._filters: list[tuple[str, str, object]] = []
        self._limit: int | None = None

    def where(self, field: str, operator: str, value: object) -> "_Query":
        self._calls.append(("where", field, operator, value))
        self._filters.append((field, operator, value))
        return self

    def order_by(self, field: str) -> "_Query":
        self._calls.append(("order_by", field))
        return self

    def limit(self, count: int) -> "_Query":
        self._calls.append(("limit", count))
        self._limit = count
        return self

    def stream(self) -> list[_Snapshot]:
        self._calls.append(("stream", self._limit))
        rows = self._rows
        for field, operator, value in self._filters:
            if operator == "==":
                rows = [row for row in rows if _path_value(row._data or {}, field) == value]
        if self._limit is None:
            raise AssertionError("Firestore query must be bounded before streaming")
        return rows[: self._limit]


class _Collection:
    def __init__(self, rows: list[_Snapshot], calls: list[tuple[Any, ...]]) -> None:
        self._rows = rows
        self._calls = calls

    def document(self, document_id: str) -> "_DocumentReference":
        self._calls.append(("document", document_id))
        return _DocumentReference(self._rows, document_id)

    def where(self, field: str, operator: str, value: object) -> _Query:
        return _Query(self._rows, self._calls).where(field, operator, value)


class _DocumentReference:
    def __init__(self, rows: list[_Snapshot], document_id: str) -> None:
        self._rows = rows
        self._document_id = document_id

    def get(self) -> _Snapshot:
        return next(
            (row for row in self._rows if row.id == self._document_id),
            _Snapshot(self._document_id, None),
        )


class _Firestore:
    def __init__(self, rows: list[_Snapshot]) -> None:
        self.rows = rows
        self.calls: list[tuple[Any, ...]] = []

    def collection(self, name: str) -> _Collection:
        self.calls.append(("collection", name))
        return _Collection(self.rows, self.calls)


class _Provider:
    def __init__(self, client: Any = None, error: Exception | None = None) -> None:
        self.client = client
        self.error = error
        self.calls = 0

    def get_client(self) -> Any:
        self.calls += 1
        if self.error is not None:
            raise self.error
        return self.client


def _path_value(data: Mapping[str, object], path: str) -> object:
    value: object = data
    for part in path.split("."):
        if not isinstance(value, Mapping):
            return None
        value = value.get(part)
    if hasattr(value, "value"):
        return value.value
    return value


def _row(document: KnowledgeDocument) -> _Snapshot:
    return _Snapshot(document.knowledge_id, document.to_firestore())


def _query(
    *,
    mode: RetrievalMode = RetrievalMode.SYNTHETIC_DEMO,
    language: SupportedLanguage | None = None,
    service_id: str | None = None,
    department_id: str | None = None,
    limit: int = 20,
    publication_state: PublicationState = PublicationState.PUBLISHED,
) -> KnowledgeCandidateQuery:
    return KnowledgeCandidateQuery(
        retrieval_mode=mode,
        language=language,
        service_id=service_id,
        department_id=department_id,
        publication_state=publication_state,
        candidate_limit=limit,
    )


def test_in_memory_repository_reads_and_filters_deterministically() -> None:
    original = get_demo_knowledge_documents()[0]
    document = KnowledgeDocument.model_validate(
        {
            **original.model_dump(mode="python"),
            "catalogue_reference": {
                "service_id": "srv_demo_example",
                "department_id": original.responsible_department_id,
            },
        }
    )
    repository = InMemoryKnowledgeRepository([document])

    assert repository.get_by_id(document.knowledge_id) == document
    assert repository.list_by_service(
        "srv_demo_example", retrieval_mode=RetrievalMode.SYNTHETIC_DEMO
    ) == [document]
    assert repository.list_by_department(
        document.responsible_department_id,
        retrieval_mode=RetrievalMode.SYNTHETIC_DEMO,
        language=SupportedLanguage.TAMIL,
    ) == [document]
    assert repository.list_candidates(_query(language=SupportedLanguage.ENGLISH)) == [document]
    assert repository.list_candidates(_query(mode=RetrievalMode.FACTUAL)) == []
    assert repository.list_candidates(_query(language=SupportedLanguage.TAMIL, limit=1)) == [
        document
    ]
    assert (
        repository.list_candidates(
            _query(language=SupportedLanguage.ENGLISH, publication_state=PublicationState.DRAFT)
        )
        == []
    )


def test_in_memory_repository_rejects_duplicate_or_invalid_records() -> None:
    document = get_demo_knowledge_documents()[0]
    with pytest.raises(ValueError, match="unique"):
        InMemoryKnowledgeRepository([document, document])

    corrupted = document.model_copy(update={"content_version": 0})
    with pytest.raises(ValidationError):
        InMemoryKnowledgeRepository([corrupted])


def test_firestore_adapter_is_lazy_and_bounds_every_candidate_query() -> None:
    document = get_demo_knowledge_documents()[0]
    client = _Firestore([_row(document)])
    provider = _Provider(client)
    repository = FirestoreKnowledgeRepository(provider)  # construction must stay lazy
    assert provider.calls == 0

    result = repository.list_candidates(_query(language=SupportedLanguage.TAMIL, limit=4))

    assert result == [document]
    assert ("collection", KNOWLEDGE_COLLECTION) in client.calls
    assert ("limit", 4) in client.calls
    assert ("stream", 4) in client.calls
    assert any(call[:3] == ("where", "publication.state", "==") for call in client.calls)
    assert any(call[:3] == ("where", "classification", "==") for call in client.calls)


def test_firestore_adapter_lookup_validates_document_id_and_content() -> None:
    document = get_demo_knowledge_documents()[0]
    client = _Firestore([_row(document)])
    repository = FirestoreKnowledgeRepository(_Provider(client))

    assert repository.get_by_id(document.knowledge_id) == document
    assert repository.get_by_id("missing_knowledge") is None

    bad_data = document.to_firestore()
    bad_data["knowledge_id"] = "different_id"
    malformed = _Snapshot(document.knowledge_id, bad_data)
    repository = FirestoreKnowledgeRepository(_Provider(_Firestore([malformed])))
    assert repository.get_by_id(document.knowledge_id) is None


def test_invalid_stored_records_are_skipped_without_exposing_payload() -> None:
    document = get_demo_knowledge_documents()[0]
    bad_data = document.to_firestore()
    bad_data["content_version"] = 0
    client = _Firestore([_Snapshot(document.knowledge_id, bad_data)])
    repository = FirestoreKnowledgeRepository(_Provider(client))

    assert repository.list_candidates(_query()) == []
    assert repository.get_by_id(document.knowledge_id) is None


def test_firestore_failure_is_safe_and_never_falls_back_to_demo_fixtures() -> None:
    provider = _Provider(error=RuntimeError("raw firestore private marker"))
    repository = FirestoreKnowledgeRepository(provider)

    with pytest.raises(KnowledgeRepositoryUnavailableError) as error:
        repository.list_candidates(_query())

    assert "raw firestore private marker" not in str(error.value)


def test_firestore_get_failure_has_no_raw_exception_details() -> None:
    provider = _Provider(error=RuntimeError("raw row private marker"))
    repository = FirestoreKnowledgeRepository(provider)

    with pytest.raises(KnowledgeRepositoryUnavailableError) as error:
        repository.get_by_id("knowledge_example_01")

    assert "raw row private marker" not in str(error.value)
