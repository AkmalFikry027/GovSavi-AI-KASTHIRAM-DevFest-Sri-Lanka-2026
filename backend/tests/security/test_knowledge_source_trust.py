"""Security tests for deterministic knowledge source and retrieval trust."""

from datetime import UTC, datetime, timedelta

import pytest

from app.core.config import Settings
from app.core.security.safety_policy import SafetyPolicy
from app.modules.knowledge.enums import (
    FreshnessStatus,
    PublicationState,
    RetrievalMode,
    SourceClassification,
    TrustReasonCode,
)
from app.modules.knowledge.fixtures import get_demo_knowledge_documents
from app.modules.knowledge.models import (
    KnowledgeDocument,
    KnowledgePublicationMetadata,
)
from app.modules.knowledge.policy import (
    DEFAULT_REVIEW_WINDOW,
    assess_freshness,
    assess_source_trust,
)
from app.modules.knowledge.review_registry import (
    InMemoryReviewRegistry,
    ReviewEvidenceEntry,
)
from tests.unit.test_knowledge_models import official_record

NOW = datetime(2026, 6, 1, tzinfo=UTC)


def policy(*, demo_mode: bool) -> SafetyPolicy:
    return SafetyPolicy(Settings(_env_file=None, app_env="development", demo_mode=demo_mode))


def registry_for(
    record: KnowledgeDocument,
    *,
    reviewers: dict[str, bool] | None = None,
    evidence: tuple[ReviewEvidenceEntry, ...] | None = None,
) -> InMemoryReviewRegistry:
    evidence_values = tuple(
        source.verification_evidence
        for source in record.sources
        if source.verification_evidence is not None
    )
    reviewer_values = {value.reviewer_ref: True for value in evidence_values}
    reviewer_values.update(reviewers or {})
    entries = evidence or tuple(ReviewEvidenceEntry(item, False) for item in evidence_values)
    return InMemoryReviewRegistry(reviewers=reviewer_values, evidence=entries)


def test_verified_current_record_is_eligible_for_factual_retrieval() -> None:
    record = official_record()
    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry_for(record),
        clock=lambda: NOW + timedelta(days=1),
    )

    assert decision.eligible is True
    assert decision.retrieval_mode is RetrievalMode.FACTUAL
    assert decision.reason_code is TrustReasonCode.ELIGIBLE_FACTUAL
    assert decision.freshness is FreshnessStatus.CURRENT


def test_default_review_deadline_expires_at_exact_boundary() -> None:
    record = official_record()
    assessment = assess_freshness(
        record,
        now=NOW + DEFAULT_REVIEW_WINDOW,
    )

    assert assessment.status is FreshnessStatus.OUTDATED
    assert assessment.reason_code is TrustReasonCode.REVIEW_DEADLINE_REACHED


def test_record_is_current_immediately_before_default_review_deadline() -> None:
    assessment = assess_freshness(
        official_record(),
        now=NOW + DEFAULT_REVIEW_WINDOW - timedelta(microseconds=1),
    )
    assert assessment.status is FreshnessStatus.CURRENT


def test_future_effective_record_is_not_factual_yet() -> None:
    record = official_record(
        sources=(
            official_record()
            .sources[0]
            .model_copy(update={"effective_at": NOW + timedelta(days=1)}),
        )
    )
    assessment = assess_freshness(record, now=NOW)
    assert assessment.status is FreshnessStatus.NOT_YET_EFFECTIVE
    assert assessment.reason_code is TrustReasonCode.NOT_YET_EFFECTIVE


def test_missing_evidence_fails_closed() -> None:
    original = official_record()
    source = original.sources[0].model_copy(update={"verification_evidence": None})
    record = original.model_copy(update={"sources": (source,)})
    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry_for(record),
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.VERIFICATION_EVIDENCE_MISSING


def test_missing_effective_date_fails_closed_as_incomplete_review_metadata() -> None:
    source = official_record().sources[0].model_copy(update={"effective_at": None})
    record = official_record().model_copy(update={"sources": (source,)})
    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry_for(record),
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.REVIEW_METADATA_MISSING


def test_tampered_model_copy_is_revalidated_before_trust_decision() -> None:
    source = official_record().sources[0]
    evidence = source.verification_evidence
    assert evidence is not None
    changed_evidence = evidence.model_copy(update={"reviewed_content_version": 7})
    changed_source = source.model_copy(update={"verification_evidence": changed_evidence})
    record = official_record().model_copy(update={"sources": (changed_source,)})

    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry_for(record),
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.INVALID_RECORD


def test_official_looking_url_does_not_create_verification_evidence() -> None:
    source = (
        official_record()
        .sources[0]
        .model_copy(
            update={
                "url": "https://department.gov.lk/official",
                "verification_evidence": None,
            }
        )
    )
    record = official_record().model_copy(update={"sources": (source,)})
    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry_for(record),
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.VERIFICATION_EVIDENCE_MISSING


def test_factual_retrieval_requires_a_trusted_registry() -> None:
    record = official_record()
    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.TRUSTED_REVIEW_REGISTRY_REQUIRED


def test_unauthorized_reviewer_is_rejected() -> None:
    record = official_record()
    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry_for(record, reviewers={"reviewer_opaque_01": False}),
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.UNAUTHORIZED_REVIEWER


def test_unknown_reviewer_is_rejected_even_if_evidence_is_present() -> None:
    record = official_record()
    source = record.sources[0]
    evidence = source.verification_evidence
    assert evidence is not None
    unknown = evidence.model_copy(update={"reviewer_ref": "reviewer_unknown_01"})
    changed_source = source.model_copy(update={"verification_evidence": unknown})
    changed_record = record.model_copy(update={"sources": (changed_source,)})
    registry = InMemoryReviewRegistry(
        reviewers={"reviewer_opaque_01": True},
        evidence=(ReviewEvidenceEntry(unknown, False),),
    )
    decision = assess_source_trust(
        changed_record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry,
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.UNKNOWN_REVIEWER


def test_fabricated_unregistered_evidence_is_rejected() -> None:
    record = official_record()
    registry = InMemoryReviewRegistry(reviewers={"reviewer_opaque_01": True}, evidence=())
    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry,
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.UNKNOWN_REVIEW_EVIDENCE


def test_revoked_evidence_is_rejected() -> None:
    record = official_record()
    evidence = record.sources[0].verification_evidence
    assert evidence is not None
    registry = InMemoryReviewRegistry(
        reviewers={"reviewer_opaque_01": True},
        evidence=(ReviewEvidenceEntry(evidence, True),),
    )
    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry,
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.REVIEW_EVIDENCE_REVOKED


def test_modified_content_after_review_fails_fingerprint_binding() -> None:
    record = official_record()
    changed_segment = record.segments[0].model_copy(update={"content": "Changed after review."})
    changed_record = record.model_copy(update={"segments": (changed_segment,)})
    decision = assess_source_trust(
        changed_record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry_for(record),
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.REVIEW_BINDING_MISMATCH


def test_changed_source_reference_invalidates_review_fingerprint() -> None:
    record = official_record()
    changed_source = record.sources[0].model_copy(
        update={"url": "https://changed.example.invalid/source"}
    )
    changed_record = record.model_copy(update={"sources": (changed_source,)})
    decision = assess_source_trust(
        changed_record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry_for(record),
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.REVIEW_BINDING_MISMATCH


def test_expired_review_evidence_is_rejected() -> None:
    source = (
        official_record()
        .sources[0]
        .model_copy(update={"review_deadline": NOW + timedelta(days=20)})
    )
    record = official_record(sources=(source,))
    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry_for(record),
        clock=lambda: NOW + timedelta(days=20),
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.REVIEW_DEADLINE_REACHED


def test_synthetic_record_never_qualifies_as_factual_or_falls_back() -> None:
    record = get_demo_knowledge_documents()[0]
    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=True),
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.retrieval_mode is None
    assert decision.classification is SourceClassification.SYNTHETIC_DEMO
    assert decision.reason_code is TrustReasonCode.SYNTHETIC_NOT_FACTUAL


def test_synthetic_record_requires_explicit_demo_context() -> None:
    decision = assess_source_trust(
        get_demo_knowledge_documents()[0],
        requested_mode=RetrievalMode.SYNTHETIC_DEMO,
        safety_policy=policy(demo_mode=True),
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.SYNTHETIC_CONTEXT_REQUIRED


def test_synthetic_record_requires_validated_demo_mode() -> None:
    decision = assess_source_trust(
        get_demo_knowledge_documents()[0],
        requested_mode=RetrievalMode.SYNTHETIC_DEMO,
        safety_policy=policy(demo_mode=False),
        demo_context=True,
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.DEMO_MODE_DISABLED


def test_explicit_synthetic_retrieval_preserves_synthetic_classification() -> None:
    decision = assess_source_trust(
        get_demo_knowledge_documents()[0],
        requested_mode=RetrievalMode.SYNTHETIC_DEMO,
        safety_policy=policy(demo_mode=True),
        demo_context=True,
    )
    assert decision.eligible is True
    assert decision.retrieval_mode is RetrievalMode.SYNTHETIC_DEMO
    assert decision.classification is SourceClassification.SYNTHETIC_DEMO
    assert decision.reason_code is TrustReasonCode.ELIGIBLE_SYNTHETIC_DEMO


@pytest.mark.parametrize(
    ("publication", "reason"),
    [
        (KnowledgePublicationMetadata(state=PublicationState.DRAFT), TrustReasonCode.DRAFT),
        (
            KnowledgePublicationMetadata(
                state=PublicationState.ARCHIVED,
                published_at=NOW,
                archived_at=NOW,
            ),
            TrustReasonCode.ARCHIVED,
        ),
        (
            KnowledgePublicationMetadata(
                state=PublicationState.UNAVAILABLE,
                unavailable_at=NOW,
            ),
            TrustReasonCode.UNAVAILABLE,
        ),
    ],
)
def test_nonpublished_lifecycle_states_are_ineligible(publication, reason) -> None:
    record = official_record(publication=publication)
    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry_for(record),
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.reason_code is reason


def test_unverified_classification_is_not_factual() -> None:
    source = (
        official_record()
        .sources[0]
        .model_copy(update={"classification": SourceClassification.UNVERIFIED})
    )
    record = official_record(
        classification=SourceClassification.UNVERIFIED,
        sources=(source,),
    )
    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry_for(record),
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.UNVERIFIED_SOURCE


def test_unsupported_schema_fails_closed_with_stable_reason() -> None:
    record = official_record(schema_version=2)
    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry_for(record),
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.UNSUPPORTED_SCHEMA_VERSION


def test_future_publication_timestamp_is_not_yet_published() -> None:
    record = official_record(
        publication=KnowledgePublicationMetadata(
            state=PublicationState.PUBLISHED,
            published_at=NOW + timedelta(days=1),
        ),
        updated_at=NOW + timedelta(days=1),
    )
    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry_for(record),
        clock=lambda: NOW,
    )
    assert decision.eligible is False
    assert decision.reason_code is TrustReasonCode.NOT_PUBLISHED


def test_naive_injected_clock_is_rejected() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        assess_freshness(official_record(), now=datetime(2026, 6, 1))


def test_policy_explanations_are_static_and_do_not_echo_content() -> None:
    private_marker = "synthetic-private-citizen-marker"
    record = official_record(
        segments=(official_record().segments[0].model_copy(update={"content": private_marker}),)
    )
    decision = assess_source_trust(
        record,
        requested_mode=RetrievalMode.FACTUAL,
        safety_policy=policy(demo_mode=False),
        review_registry=registry_for(record),
        clock=lambda: NOW + DEFAULT_REVIEW_WINDOW,
    )
    assert decision.reason_code is TrustReasonCode.REVIEW_DEADLINE_REACHED
    assert private_marker not in decision.message
