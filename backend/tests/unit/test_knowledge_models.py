"""Validation tests for the supplementary knowledge domain models."""

from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from app.modules.catalog.models import MultilingualText
from app.modules.knowledge.enums import PublicationState, SourceClassification
from app.modules.knowledge.fixtures import get_demo_knowledge_documents
from app.modules.knowledge.models import (
    KnowledgeContentSegment,
    KnowledgeDocument,
    KnowledgePublicationMetadata,
    SourceReference,
    SourceVerificationEvidence,
    VerificationMethod,
)
from app.modules.knowledge.provenance import knowledge_content_fingerprint
from app.shared.schemas.domain import SupportedLanguage

NOW = datetime(2026, 6, 1, tzinfo=UTC)


def official_record(**changes: object) -> KnowledgeDocument:
    evidence_id = "review_evidence_01"
    reviewer_ref = "reviewer_opaque_01"
    method = VerificationMethod.HUMAN_OFFICIAL_SOURCE_REVIEW
    source = SourceReference(
        source_id="source_official_01",
        title="Official source title",
        url="https://public.example.invalid/source",
        classification=SourceClassification.VERIFIED_OFFICIAL,
        verified_at=NOW,
        effective_at=NOW,
        review_deadline=NOW + timedelta(days=90),
    )
    values: dict[str, object] = {
        "knowledge_id": "knowledge_example_01",
        "schema_version": 1,
        "content_version": 1,
        "topic": "supplementary_explanation",
        "title": MultilingualText(en="Supplementary example"),
        "search_keywords": ("example",),
        "responsible_department_id": "dept_example_01",
        "classification": SourceClassification.VERIFIED_OFFICIAL,
        "sources": (source,),
        "segments": (
            KnowledgeContentSegment(
                segment_id="segment_example_en",
                language=SupportedLanguage.ENGLISH,
                content="Supplementary explanation only.",
                source_ids=("source_official_01",),
            ),
        ),
        "publication": KnowledgePublicationMetadata(
            state=PublicationState.PUBLISHED,
            published_at=NOW,
        ),
        "created_at": NOW,
        "updated_at": NOW,
    }
    values.update(changes)
    source_values = values["sources"]
    assert isinstance(source_values, tuple)
    values["sources"] = tuple(
        source.model_copy(update={"verification_evidence": None})
        for source in source_values
        if isinstance(source, SourceReference)
    )
    draft = KnowledgeDocument(**values)
    fingerprint = knowledge_content_fingerprint(draft)
    source_ids = tuple(sorted(source.source_id for source in draft.sources))
    reviewed_sources = tuple(
        source.model_copy(
            update={
                "verification_evidence": SourceVerificationEvidence(
                    evidence_id=evidence_id,
                    source_id=source.source_id,
                    reviewer_ref=reviewer_ref,
                    reviewed_knowledge_id=draft.knowledge_id,
                    reviewed_at=NOW,
                    reviewed_content_version=draft.content_version,
                    content_fingerprint=fingerprint,
                    reviewed_source_ids=source_ids,
                    review_deadline=source.review_deadline,
                    method=method,
                )
            }
        )
        for source in draft.sources
    )
    final_values = {**draft.model_dump(mode="python"), "sources": reviewed_sources}
    return KnowledgeDocument.model_validate(final_values)


def test_demo_fixture_has_synthetic_content_in_all_supported_languages() -> None:
    document = get_demo_knowledge_documents()[0]

    assert document.classification is SourceClassification.SYNTHETIC_DEMO
    assert {segment.language for segment in document.segments} == set(SupportedLanguage)
    assert all(
        "fictional" in segment.content.lower() or "GovSavi" in segment.content
        for segment in document.segments
    )


@pytest.mark.parametrize("knowledge_id", ["", "Bad ID", "../escape", "a"])
def test_invalid_knowledge_identifiers_are_rejected(knowledge_id: str) -> None:
    with pytest.raises(ValidationError):
        official_record(knowledge_id=knowledge_id)


def test_unsupported_language_is_rejected() -> None:
    with pytest.raises(ValidationError):
        KnowledgeContentSegment(
            segment_id="segment_example_fr",
            language="fr",
            content="Unsupported language.",
            source_ids=("source_official_01",),
        )


def test_document_can_represent_new_schema_version_for_policy_rejection() -> None:
    assert official_record(schema_version=2).schema_version == 2


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert(1)",
        "file:///tmp/source",
        "http://public.example.invalid/source",
        "https://user:password@public.example.invalid/source",
        "not a url",
        "https:///missing-host",
    ],
)
def test_unsafe_or_malformed_source_urls_are_rejected(url: str) -> None:
    with pytest.raises(ValidationError):
        SourceReference(
            source_id="source_example_01",
            title="Source",
            url=url,
            classification=SourceClassification.UNVERIFIED,
        )


def test_source_specific_review_deadline_may_shorten_but_not_extend_default() -> None:
    source = SourceReference(
        source_id="source_official_01",
        title="Source",
        url="https://public.example.invalid/source",
        classification=SourceClassification.VERIFIED_OFFICIAL,
        verified_at=NOW,
        effective_at=NOW,
        review_deadline=NOW + timedelta(days=30),
    )
    assert source.review_deadline == NOW + timedelta(days=30)
    with pytest.raises(ValidationError):
        SourceReference(
            source_id="source_official_02",
            title="Source",
            url="https://public.example.invalid/source",
            classification=SourceClassification.VERIFIED_OFFICIAL,
            verified_at=NOW,
            effective_at=NOW,
            review_deadline=NOW + timedelta(days=91),
        )


def test_verification_evidence_must_match_source_and_content_version() -> None:
    record = official_record()
    evidence = record.sources[0].verification_evidence
    assert evidence is not None
    changed_source = record.sources[0].model_copy(
        update={
            "verification_evidence": evidence.model_copy(update={"reviewed_content_version": 2})
        }
    )
    with pytest.raises(ValidationError):
        KnowledgeDocument.model_validate(
            {**record.model_dump(mode="python"), "sources": (changed_source,)}
        )


@pytest.mark.parametrize(
    ("state", "timestamps"),
    [
        (PublicationState.DRAFT, {"published_at": NOW}),
        (PublicationState.PUBLISHED, {}),
        (PublicationState.ARCHIVED, {"published_at": NOW}),
        (PublicationState.UNAVAILABLE, {}),
        (
            PublicationState.ARCHIVED,
            {"published_at": NOW, "archived_at": NOW - timedelta(seconds=1)},
        ),
    ],
)
def test_contradictory_publication_lifecycle_is_rejected(
    state: PublicationState,
    timestamps: dict[str, datetime],
) -> None:
    with pytest.raises(ValidationError):
        KnowledgePublicationMetadata(state=state, **timestamps)


def test_naive_timestamps_are_rejected() -> None:
    with pytest.raises(ValidationError):
        official_record(created_at=datetime(2026, 6, 1))


def test_document_segment_must_reference_a_document_source() -> None:
    with pytest.raises(ValidationError):
        official_record(
            segments=(
                KnowledgeContentSegment(
                    segment_id="segment_wrong_source",
                    language=SupportedLanguage.ENGLISH,
                    content="Not traceable.",
                    source_ids=("source_unknown_01",),
                ),
            )
        )


def test_catalogue_department_reference_must_match_responsible_department() -> None:
    with pytest.raises(ValidationError):
        official_record(
            catalogue_reference={
                "service_id": "srv_example_01",
                "department_id": "dept_other_01",
            }
        )


def test_keywords_must_be_unique_and_trimmed() -> None:
    with pytest.raises(ValidationError):
        official_record(search_keywords=("example", " example "))
