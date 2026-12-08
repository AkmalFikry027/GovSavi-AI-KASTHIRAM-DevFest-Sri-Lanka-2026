"""Pure deterministic publication, freshness, and retrieval trust decisions."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from types import MappingProxyType

from pydantic import ValidationError

from app.core.security.safety_policy import Operation, SafetyPolicy
from app.modules.knowledge.enums import (
    FreshnessStatus,
    PublicationState,
    RetrievalMode,
    SourceClassification,
    TrustReasonCode,
)
from app.modules.knowledge.models import KnowledgeDocument
from app.modules.knowledge.provenance import knowledge_content_fingerprint
from app.modules.knowledge.review_registry import ReviewerState, ReviewRegistry

DEFAULT_REVIEW_WINDOW = timedelta(days=90)
SUPPORTED_KNOWLEDGE_SCHEMA_VERSIONS = frozenset({1})
Clock = Callable[[], datetime]


def utc_now() -> datetime:
    """Return the current timezone-aware UTC instant."""
    return datetime.now(UTC)


@dataclass(frozen=True, slots=True)
class FreshnessAssessment:
    status: FreshnessStatus
    reason_code: TrustReasonCode


@dataclass(frozen=True, slots=True)
class SourceTrustDecision:
    eligible: bool
    retrieval_mode: RetrievalMode | None
    classification: SourceClassification
    freshness: FreshnessStatus
    reason_code: TrustReasonCode
    message: str


_SAFE_MESSAGES = MappingProxyType(
    {
        TrustReasonCode.ELIGIBLE_FACTUAL: (
            "Verified current information is eligible for factual retrieval."
        ),
        TrustReasonCode.ELIGIBLE_SYNTHETIC_DEMO: "Synthetic content is eligible only in demo mode.",
        TrustReasonCode.DRAFT: "This information is not published.",
        TrustReasonCode.NOT_PUBLISHED: "This information is not published.",
        TrustReasonCode.ARCHIVED: "This information is archived.",
        TrustReasonCode.UNAVAILABLE: "This information is unavailable.",
        TrustReasonCode.UNSUPPORTED_SCHEMA_VERSION: "This information version is not supported.",
        TrustReasonCode.SYNTHETIC_NOT_FACTUAL: (
            "Synthetic information cannot support factual answers."
        ),
        TrustReasonCode.UNVERIFIED_SOURCE: "This information has not been verified.",
        TrustReasonCode.WRONG_RETRIEVAL_CLASSIFICATION: (
            "This information does not match the requested retrieval mode."
        ),
        TrustReasonCode.INVALID_RECORD: "This information record failed integrity validation.",
        TrustReasonCode.VERIFICATION_EVIDENCE_MISSING: "Verification evidence is unavailable.",
        TrustReasonCode.VERIFICATION_EVIDENCE_MISMATCH: (
            "Verification evidence does not match this content version."
        ),
        TrustReasonCode.TRUSTED_REVIEW_REGISTRY_REQUIRED: (
            "Trusted review evidence is unavailable."
        ),
        TrustReasonCode.UNKNOWN_REVIEWER: "The source reviewer is not registered.",
        TrustReasonCode.UNAUTHORIZED_REVIEWER: "The source reviewer is not authorized.",
        TrustReasonCode.UNKNOWN_REVIEW_EVIDENCE: "The review evidence is not registered.",
        TrustReasonCode.REVIEW_EVIDENCE_REVOKED: "The source review evidence was revoked.",
        TrustReasonCode.REVIEW_BINDING_MISMATCH: (
            "Review evidence does not match the current knowledge content."
        ),
        TrustReasonCode.REVIEW_METADATA_MISSING: "Source review metadata is incomplete.",
        TrustReasonCode.NOT_YET_EFFECTIVE: "This information is not yet effective.",
        TrustReasonCode.REVIEW_DEADLINE_REACHED: "This information requires a new source review.",
        TrustReasonCode.SYNTHETIC_CONTEXT_REQUIRED: (
            "Synthetic retrieval requires an explicit demo context."
        ),
        TrustReasonCode.DEMO_MODE_DISABLED: "Demo mode is not enabled for this operation.",
    }
)


def assess_freshness(document: KnowledgeDocument, *, now: datetime) -> FreshnessAssessment:
    """Assess source effective and review windows using an injected aware UTC instant."""
    instant = _as_utc(now)
    if not document.sources:
        return FreshnessAssessment(FreshnessStatus.UNKNOWN, TrustReasonCode.REVIEW_METADATA_MISSING)
    for source in document.sources:
        if source.verified_at is None or source.effective_at is None:
            return FreshnessAssessment(
                FreshnessStatus.UNKNOWN, TrustReasonCode.REVIEW_METADATA_MISSING
            )
    if any(source.effective_at > instant for source in document.sources if source.effective_at):
        return FreshnessAssessment(
            FreshnessStatus.NOT_YET_EFFECTIVE, TrustReasonCode.NOT_YET_EFFECTIVE
        )
    for source in document.sources:
        assert source.verified_at is not None
        deadline = source.review_deadline or source.verified_at + DEFAULT_REVIEW_WINDOW
        if instant >= deadline:
            return FreshnessAssessment(
                FreshnessStatus.OUTDATED, TrustReasonCode.REVIEW_DEADLINE_REACHED
            )
    return FreshnessAssessment(FreshnessStatus.CURRENT, TrustReasonCode.ELIGIBLE_FACTUAL)


def assess_source_trust(
    document: KnowledgeDocument,
    *,
    requested_mode: RetrievalMode,
    safety_policy: SafetyPolicy,
    review_registry: ReviewRegistry | None = None,
    demo_context: bool = False,
    clock: Clock = utc_now,
) -> SourceTrustDecision:
    """Return whether this record can be retrieved in exactly the requested trust context."""
    try:
        record = KnowledgeDocument.model_validate(document.model_dump(mode="python"))
    except (AttributeError, TypeError, ValidationError):
        classification = getattr(document, "classification", SourceClassification.UNVERIFIED)
        try:
            safe_classification = SourceClassification(classification)
        except (TypeError, ValueError):
            safe_classification = SourceClassification.UNVERIFIED
        return SourceTrustDecision(
            eligible=False,
            retrieval_mode=None,
            classification=safe_classification,
            freshness=FreshnessStatus.UNKNOWN,
            reason_code=TrustReasonCode.INVALID_RECORD,
            message=_SAFE_MESSAGES[TrustReasonCode.INVALID_RECORD],
        )

    instant = _as_utc(clock())
    publication_reason = _publication_reason(record.publication.state)
    if (
        publication_reason is None
        and record.publication.published_at is not None
        and record.publication.published_at > instant
    ):
        publication_reason = TrustReasonCode.NOT_PUBLISHED
    if publication_reason is not None:
        return _decision(record, requested_mode, FreshnessStatus.UNKNOWN, publication_reason)
    if record.schema_version not in SUPPORTED_KNOWLEDGE_SCHEMA_VERSIONS:
        return _decision(
            record,
            requested_mode,
            FreshnessStatus.UNKNOWN,
            TrustReasonCode.UNSUPPORTED_SCHEMA_VERSION,
        )

    if requested_mode is RetrievalMode.SYNTHETIC_DEMO:
        if not demo_context:
            return _decision(
                record,
                requested_mode,
                FreshnessStatus.UNKNOWN,
                TrustReasonCode.SYNTHETIC_CONTEXT_REQUIRED,
            )
        safety_decision = safety_policy.evaluate(Operation.SYNTHETIC_KNOWLEDGE_RETRIEVAL)
        if not safety_decision.permitted:
            return _decision(
                record,
                requested_mode,
                FreshnessStatus.UNKNOWN,
                TrustReasonCode.DEMO_MODE_DISABLED,
            )
        if record.classification is not SourceClassification.SYNTHETIC_DEMO:
            return _decision(
                record,
                requested_mode,
                FreshnessStatus.UNKNOWN,
                TrustReasonCode.WRONG_RETRIEVAL_CLASSIFICATION,
            )
        return _decision(
            record,
            requested_mode,
            FreshnessStatus.UNKNOWN,
            TrustReasonCode.ELIGIBLE_SYNTHETIC_DEMO,
        )

    if record.classification is SourceClassification.SYNTHETIC_DEMO:
        return _decision(
            record,
            requested_mode,
            FreshnessStatus.UNKNOWN,
            TrustReasonCode.SYNTHETIC_NOT_FACTUAL,
        )
    if record.classification is not SourceClassification.VERIFIED_OFFICIAL:
        return _decision(
            record, requested_mode, FreshnessStatus.UNKNOWN, TrustReasonCode.UNVERIFIED_SOURCE
        )
    if not record.sources or any(source.verification_evidence is None for source in record.sources):
        return _decision(
            record,
            requested_mode,
            FreshnessStatus.UNKNOWN,
            TrustReasonCode.VERIFICATION_EVIDENCE_MISSING,
        )
    if any(source.verified_at is None or source.effective_at is None for source in record.sources):
        return _decision(
            record,
            requested_mode,
            FreshnessStatus.UNKNOWN,
            TrustReasonCode.REVIEW_METADATA_MISSING,
        )
    if review_registry is None:
        return _decision(
            record,
            requested_mode,
            FreshnessStatus.UNKNOWN,
            TrustReasonCode.TRUSTED_REVIEW_REGISTRY_REQUIRED,
        )
    evidence_reason = _validate_trusted_review_evidence(record, review_registry)
    if evidence_reason is not None:
        return _decision(
            record,
            requested_mode,
            FreshnessStatus.UNKNOWN,
            evidence_reason,
        )
    freshness = assess_freshness(record, now=instant)
    return _decision(record, requested_mode, freshness.status, freshness.reason_code)


def _validate_trusted_review_evidence(
    document: KnowledgeDocument,
    review_registry: ReviewRegistry,
) -> TrustReasonCode | None:
    fingerprint = knowledge_content_fingerprint(document)
    source_ids = tuple(sorted(source.source_id for source in document.sources))
    for source in document.sources:
        evidence = source.verification_evidence
        if evidence is None:
            return TrustReasonCode.VERIFICATION_EVIDENCE_MISSING
        state = review_registry.reviewer_state(evidence.reviewer_ref)
        if state is ReviewerState.UNKNOWN:
            return TrustReasonCode.UNKNOWN_REVIEWER
        if state is ReviewerState.UNAUTHORIZED:
            return TrustReasonCode.UNAUTHORIZED_REVIEWER
        trusted_entry = review_registry.get_evidence(evidence.evidence_id)
        if trusted_entry is None:
            return TrustReasonCode.UNKNOWN_REVIEW_EVIDENCE
        if trusted_entry.revoked:
            return TrustReasonCode.REVIEW_EVIDENCE_REVOKED
        if trusted_entry.evidence != evidence:
            return TrustReasonCode.VERIFICATION_EVIDENCE_MISMATCH
        if (
            evidence.reviewed_knowledge_id != document.knowledge_id
            or evidence.reviewed_content_version != document.content_version
            or evidence.content_fingerprint != fingerprint
            or evidence.reviewed_source_ids != source_ids
            or evidence.source_id != source.source_id
            or evidence.reviewed_at != source.verified_at
            or evidence.review_deadline != source.review_deadline
        ):
            return TrustReasonCode.REVIEW_BINDING_MISMATCH
    return None


def _publication_reason(state: PublicationState) -> TrustReasonCode | None:
    return {
        PublicationState.DRAFT: TrustReasonCode.DRAFT,
        PublicationState.ARCHIVED: TrustReasonCode.ARCHIVED,
        PublicationState.UNAVAILABLE: TrustReasonCode.UNAVAILABLE,
    }.get(state)


def _decision(
    document: KnowledgeDocument,
    requested_mode: RetrievalMode,
    freshness: FreshnessStatus,
    reason_code: TrustReasonCode,
) -> SourceTrustDecision:
    eligible = reason_code in {
        TrustReasonCode.ELIGIBLE_FACTUAL,
        TrustReasonCode.ELIGIBLE_SYNTHETIC_DEMO,
    }
    return SourceTrustDecision(
        eligible=eligible,
        retrieval_mode=requested_mode if eligible else None,
        classification=document.classification,
        freshness=freshness,
        reason_code=reason_code,
        message=_SAFE_MESSAGES[reason_code],
    )


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Trust assessment requires a timezone-aware clock")
    return value.astimezone(UTC)
