"""Read-only trusted boundary for reviewer authorization and review evidence."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Protocol, runtime_checkable

from pydantic import ValidationError

from app.db.firestore import FirestoreClientProvider
from app.modules.knowledge.models import SourceVerificationEvidence

REVIEWERS_COLLECTION = "knowledge_reviewers"
EVIDENCE_COLLECTION = "knowledge_review_evidence"
KNOWLEDGE_REVIEW_PERMISSION = "knowledge_review"


class ReviewerState(StrEnum):
    UNKNOWN = "unknown"
    UNAUTHORIZED = "unauthorized"
    AUTHORIZED = "authorized"


@dataclass(frozen=True, slots=True)
class ReviewEvidenceEntry:
    evidence: SourceVerificationEvidence
    revoked: bool


class ReviewRegistryUnavailableError(RuntimeError):
    """Safe failure when trusted review state cannot be resolved."""

    def __init__(self) -> None:
        super().__init__("Trusted knowledge review state is unavailable")


@runtime_checkable
class ReviewRegistry(Protocol):
    """Read-only server-controlled reviewer and evidence resolution contract."""

    def reviewer_state(self, reviewer_ref: str) -> ReviewerState: ...

    def get_evidence(self, evidence_id: str) -> ReviewEvidenceEntry | None: ...


class InMemoryReviewRegistry:
    """Immutable trusted configuration and evidence snapshot for tests/prototype use."""

    def __init__(
        self,
        *,
        reviewers: Mapping[str, bool],
        evidence: Sequence[ReviewEvidenceEntry],
    ) -> None:
        records: dict[str, ReviewEvidenceEntry] = {}
        for entry in evidence:
            evidence_id = entry.evidence.evidence_id
            if evidence_id in records:
                raise ValueError("Review evidence identifiers must be unique")
            records[evidence_id] = entry
        self._reviewers = MappingProxyType(dict(reviewers))
        self._evidence = MappingProxyType(records)

    def reviewer_state(self, reviewer_ref: str) -> ReviewerState:
        authorized = self._reviewers.get(reviewer_ref)
        if authorized is None:
            return ReviewerState.UNKNOWN
        return ReviewerState.AUTHORIZED if authorized else ReviewerState.UNAUTHORIZED

    def get_evidence(self, evidence_id: str) -> ReviewEvidenceEntry | None:
        return self._evidence.get(evidence_id)


class FirestoreReviewRegistry:
    """Read-only Firestore resolver; reviewer records are provisioned out of band."""

    def __init__(self, provider: FirestoreClientProvider) -> None:
        self._provider = provider

    def reviewer_state(self, reviewer_ref: str) -> ReviewerState:
        try:
            snapshot = (
                self._provider.get_client()
                .collection(REVIEWERS_COLLECTION)
                .document(reviewer_ref)
                .get()
            )
            if not snapshot.exists:
                return ReviewerState.UNKNOWN
            data = snapshot.to_dict()
            if not isinstance(data, Mapping):
                return ReviewerState.UNAUTHORIZED
            permissions = data.get("permissions")
            active = data.get("active") is True
            allowed = (
                isinstance(permissions, list)
                and KNOWLEDGE_REVIEW_PERMISSION in permissions
                and active
            )
            return ReviewerState.AUTHORIZED if allowed else ReviewerState.UNAUTHORIZED
        except Exception:
            raise ReviewRegistryUnavailableError() from None

    def get_evidence(self, evidence_id: str) -> ReviewEvidenceEntry | None:
        try:
            snapshot = (
                self._provider.get_client()
                .collection(EVIDENCE_COLLECTION)
                .document(evidence_id)
                .get()
            )
            if not snapshot.exists:
                return None
            data: Any = snapshot.to_dict()
            if not isinstance(data, Mapping):
                return None
            evidence_fields = {
                key: value for key, value in data.items() if key not in {"revoked", "revoked_at"}
            }
            evidence = SourceVerificationEvidence.model_validate(evidence_fields)
            revoked = data.get("revoked") is True or data.get("revoked_at") is not None
            return ReviewEvidenceEntry(evidence=evidence, revoked=revoked)
        except ValidationError:
            return None
        except Exception:
            raise ReviewRegistryUnavailableError() from None
