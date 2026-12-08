"""Trusted reviewer/evidence registry boundary tests using Firestore doubles."""

from typing import Any

from app.modules.knowledge.models import SourceVerificationEvidence
from app.modules.knowledge.review_registry import (
    EVIDENCE_COLLECTION,
    KNOWLEDGE_REVIEW_PERMISSION,
    REVIEWERS_COLLECTION,
    FirestoreReviewRegistry,
    InMemoryReviewRegistry,
    ReviewerState,
    ReviewEvidenceEntry,
    ReviewRegistryUnavailableError,
)
from tests.unit.test_knowledge_models import official_record


class _Snapshot:
    def __init__(self, data: dict[str, Any] | None) -> None:
        self.exists = data is not None
        self._data = data

    def to_dict(self) -> dict[str, Any] | None:
        return self._data


class _Document:
    def __init__(self, rows: dict[tuple[str, str], dict[str, Any]]) -> None:
        self._rows = rows
        self._collection = ""
        self._document_id = ""

    def collection(self, name: str) -> "_Document":
        self._collection = name
        return self

    def document(self, document_id: str) -> "_Document":
        self._document_id = document_id
        return self

    def get(self) -> _Snapshot:
        return _Snapshot(self._rows.get((self._collection, self._document_id)))


class _Provider:
    def __init__(self, rows: dict[tuple[str, str], dict[str, Any]] | None = None) -> None:
        self.client = _Document(rows or {})
        self.calls = 0

    def get_client(self) -> _Document:
        self.calls += 1
        return self.client


def _evidence() -> SourceVerificationEvidence:
    value = official_record().sources[0].verification_evidence
    assert value is not None
    return value


def test_in_memory_registry_distinguishes_unknown_and_unauthorized_reviewers() -> None:
    evidence = _evidence()
    registry = InMemoryReviewRegistry(
        reviewers={evidence.reviewer_ref: False},
        evidence=(ReviewEvidenceEntry(evidence, False),),
    )

    assert registry.reviewer_state("reviewer_missing_01") is ReviewerState.UNKNOWN
    assert registry.reviewer_state(evidence.reviewer_ref) is ReviewerState.UNAUTHORIZED
    assert registry.get_evidence(evidence.evidence_id) == ReviewEvidenceEntry(evidence, False)
    assert registry.get_evidence("evidence_missing_01") is None
    assert not hasattr(registry, "register_reviewer")


def test_firestore_review_registry_uses_server_owned_reviewer_permissions() -> None:
    evidence = _evidence()
    stored_evidence = evidence.model_dump(mode="python")
    provider = _Provider(
        {
            (
                REVIEWERS_COLLECTION,
                evidence.reviewer_ref,
            ): {"active": True, "permissions": [KNOWLEDGE_REVIEW_PERMISSION]},
            (EVIDENCE_COLLECTION, evidence.evidence_id): stored_evidence,
        }
    )
    registry = FirestoreReviewRegistry(provider)  # lazy: no DB read until methods are used
    assert provider.calls == 0

    assert registry.reviewer_state(evidence.reviewer_ref) is ReviewerState.AUTHORIZED
    assert registry.get_evidence(evidence.evidence_id) == ReviewEvidenceEntry(evidence, False)
    assert provider.calls == 2


def test_firestore_review_registry_denies_inactive_or_wrong_permission_reviewers() -> None:
    provider = _Provider(
        {
            (REVIEWERS_COLLECTION, "reviewer_inactive_01"): {
                "active": False,
                "permissions": [KNOWLEDGE_REVIEW_PERMISSION],
            },
            (REVIEWERS_COLLECTION, "reviewer_wrong_role_01"): {
                "active": True,
                "permissions": ["citizen"],
            },
        }
    )
    registry = FirestoreReviewRegistry(provider)

    assert registry.reviewer_state("reviewer_inactive_01") is ReviewerState.UNAUTHORIZED
    assert registry.reviewer_state("reviewer_wrong_role_01") is ReviewerState.UNAUTHORIZED
    assert registry.reviewer_state("reviewer_unknown_01") is ReviewerState.UNKNOWN


def test_firestore_registry_exposes_revocation_and_fails_closed_on_bad_evidence() -> None:
    evidence = _evidence()
    revoked_data = evidence.model_dump(mode="python")
    revoked_data["revoked_at"] = evidence.reviewed_at
    malformed_data = {"evidence_id": evidence.evidence_id}
    provider = _Provider(
        {
            (EVIDENCE_COLLECTION, evidence.evidence_id): revoked_data,
            (EVIDENCE_COLLECTION, "review_evidence_bad"): malformed_data,
        }
    )
    registry = FirestoreReviewRegistry(provider)

    assert registry.get_evidence(evidence.evidence_id) == ReviewEvidenceEntry(evidence, True)
    assert registry.get_evidence("review_evidence_bad") is None


def test_firestore_registry_database_errors_are_redacted() -> None:
    class FailingProvider:
        def get_client(self) -> None:
            raise RuntimeError("private firestore connection marker")

    registry = FirestoreReviewRegistry(FailingProvider())  # type: ignore[arg-type]
    try:
        registry.reviewer_state("reviewer_opaque_01")
    except ReviewRegistryUnavailableError as error:
        assert "private firestore connection marker" not in str(error)
    else:
        raise AssertionError("Expected trusted review lookup to fail closed")
