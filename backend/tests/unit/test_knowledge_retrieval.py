"""Deterministic multilingual retrieval and read-through catalogue tests."""

from datetime import UTC, datetime

import pytest

from app.core.config import Settings
from app.core.security.safety_policy import SafetyPolicy
from app.modules.catalog.models import (
    FeeStructure,
    GovernmentService,
    MultilingualText,
    ServiceCategory,
    SourceMetadata,
    VerificationStatus,
)
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.knowledge.catalog_adapter import CatalogueAdapter
from app.modules.knowledge.enums import (
    FreshnessStatus,
    RetrievalMode,
    SourceClassification,
)
from app.modules.knowledge.fixtures import get_demo_knowledge_documents
from app.modules.knowledge.models import KnowledgeDocument
from app.modules.knowledge.repository import InMemoryKnowledgeRepository
from app.modules.knowledge.retrieval import (
    MultilingualRetrievalEngine,
    RetrievalRequest,
    RetrievalStatus,
    normalize_text,
    tokenize,
)
from app.modules.knowledge.review_registry import InMemoryReviewRegistry, ReviewEvidenceEntry
from app.shared.schemas.domain import SupportedLanguage
from tests.unit.test_knowledge_models import official_record

NOW = datetime(2026, 6, 1, tzinfo=UTC)


@pytest.mark.asyncio
@pytest.mark.parametrize("query", ["no", "the", "is", "my", "no unrelated phrase"])
async def test_generic_word_overlap_is_not_evidence(query: str) -> None:
    result = await _engine(get_demo_knowledge_documents()).retrieve(
        RetrievalRequest(
            query=query,
            requested_language=SupportedLanguage.ENGLISH,
            mode=RetrievalMode.SYNTHETIC_DEMO,
            demo_context=True,
        )
    )
    assert result.status is RetrievalStatus.INSUFFICIENT_INFORMATION
    assert result.hits == ()


@pytest.mark.asyncio
async def test_catalogue_language_bonus_cannot_create_relevance() -> None:
    safety = _safety(demo_mode=True)
    result = await _engine(
        [], catalogue=CatalogueAdapter(_synthetic_passport_catalogue(), safety)
    ).retrieve(
        RetrievalRequest(
            query="unrelated botanical question",
            requested_language=SupportedLanguage.ENGLISH,
            mode=RetrievalMode.SYNTHETIC_DEMO,
            demo_context=True,
            service_id="srv_synthetic_passport_example",
        )
    )
    assert result.hits == ()


def _safety(*, demo_mode: bool) -> SafetyPolicy:
    return SafetyPolicy(Settings(_env_file=None, app_env="development", demo_mode=demo_mode))


def _empty_registry() -> InMemoryReviewRegistry:
    return InMemoryReviewRegistry(reviewers={}, evidence=())


def _synthetic_passport_catalogue() -> InMemoryCatalogRepository:
    """Build isolated, fictional passport wording for catalogue adapter tests."""
    service = GovernmentService(
        service_id="srv_synthetic_passport_example",
        department_id="dept_synthetic_examples",
        category=ServiceCategory.IDENTITY_AND_TRAVEL,
        title=MultilingualText(
            en="Fictional passport application example",
            si="ප්‍රබන්ධ ගමන් බලපත්‍ර අයදුම් උදාහරණය",
            ta="கற்பனை கடவுச்சீட்டு விண்ணப்ப எடுத்துக்காட்டு",
        ),
        description=MultilingualText(
            en="This fictional example contains no government procedure.",
            si="මෙම ප්‍රබන්ධ උදාහරණයේ රාජ්‍ය ක්‍රියාපටිපාටියක් නොමැත.",
            ta="இந்த கற்பனை எடுத்துக்காட்டில் அரசாங்க நடைமுறை இல்லை.",
        ),
        fee_structure=FeeStructure(is_free=True),
        processing_time=MultilingualText(en="Fictional example only"),
        search_keywords=["passport"],
        source_metadata=SourceMetadata(
            source_name="Synthetic test fixture",
            last_reviewed_date="2026-06-01",
            verification_status=VerificationStatus.SYNTHETIC_DEMO,
            disclaimer="Fictional test content; not government information.",
        ),
    )
    return InMemoryCatalogRepository(services=[service], departments=[])


def _authorized_registry(document: KnowledgeDocument) -> InMemoryReviewRegistry:
    evidence = tuple(
        source.verification_evidence
        for source in document.sources
        if source.verification_evidence is not None
    )
    reviewer_map = {item.reviewer_ref: True for item in evidence}
    evidence_entries = tuple(ReviewEvidenceEntry(item, False) for item in evidence)
    return InMemoryReviewRegistry(reviewers=reviewer_map, evidence=evidence_entries)


def _engine(
    documents: list[KnowledgeDocument],
    *,
    demo_mode: bool = True,
    catalogue: CatalogueAdapter | None = None,
    aliases: dict[str, tuple[str, ...]] | None = None,
) -> MultilingualRetrievalEngine:
    registry = _authorized_registry(documents[0]) if documents else _empty_registry()
    return MultilingualRetrievalEngine(
        repository=InMemoryKnowledgeRepository(documents),
        review_registry=registry,
        safety_policy=_safety(demo_mode=demo_mode),
        catalogue_adapter=catalogue,
        curated_aliases=aliases,
        clock=lambda: NOW,
    )


@pytest.mark.asyncio
async def test_english_retrieval_returns_stable_source_and_version_metadata() -> None:
    engine = _engine(get_demo_knowledge_documents())
    result = await engine.retrieve(
        RetrievalRequest(
            query="fictional demonstration explanation",
            requested_language=SupportedLanguage.ENGLISH,
            mode=RetrievalMode.SYNTHETIC_DEMO,
            demo_context=True,
        )
    )

    assert result.status is RetrievalStatus.FOUND
    hit = result.hits[0]
    assert hit.record_id == "demo_knowledge_civic_example"
    assert hit.segment_id == "demo_civic_example_en"
    assert hit.content_version == 1
    assert hit.source_reference_ids == ("source_demo_civic_example",)
    assert hit.content_language is SupportedLanguage.ENGLISH
    assert hit.language_fallback is False
    assert hit.classification is SourceClassification.SYNTHETIC_DEMO
    assert hit.freshness is FreshnessStatus.UNKNOWN
    assert hit.is_synthetic_demo is True


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("query", "language", "segment_id"),
    [
        (
            "ප්‍රබන්ධ ආදර්ශ පැහැදිලි කිරීම",
            SupportedLanguage.SINHALA,
            "demo_civic_example_si",
        ),
        (
            "கற்பனை மாதிரி விளக்கம்",
            SupportedLanguage.TAMIL,
            "demo_civic_example_ta",
        ),
    ],
)
async def test_native_script_retrieval_prefers_requested_language(
    query: str,
    language: SupportedLanguage,
    segment_id: str,
) -> None:
    result = await _engine(get_demo_knowledge_documents()).retrieve(
        RetrievalRequest(
            query=query,
            requested_language=language,
            mode=RetrievalMode.SYNTHETIC_DEMO,
            demo_context=True,
        )
    )

    assert result.status is RetrievalStatus.FOUND
    assert result.hits[0].segment_id == segment_id
    assert result.hits[0].content_language is language
    assert result.hits[0].language_fallback is False


def test_unicode_normalization_preserves_sinhala_and_tamil_marks() -> None:
    assert normalize_text("  PASSPORT\t DEMO ") == "passport demo"
    tamil = "கேள்வி"
    normalized = normalize_text(tamil)
    tokens = tokenize(tamil)
    assert normalized == tamil
    assert tokens == (tamil,)
    assert "ே" in normalized


@pytest.mark.asyncio
async def test_exact_title_outscores_curated_keyword_match() -> None:
    title_record = get_demo_knowledge_documents()[0]
    keyword_record = title_record.model_copy(
        update={
            "knowledge_id": "demo_knowledge_keyword_only",
            "title": MultilingualText(en="A different guide"),
            "search_keywords": ("fictional demonstration explanation",),
        }
    )
    result = await _engine([keyword_record, title_record]).retrieve(
        RetrievalRequest(
            query="fictional demonstration explanation",
            requested_language=SupportedLanguage.ENGLISH,
            mode=RetrievalMode.SYNTHETIC_DEMO,
            demo_context=True,
        )
    )

    assert [hit.record_id for hit in result.hits] == [
        "demo_knowledge_civic_example",
        "demo_knowledge_keyword_only",
    ]
    assert result.hits[0].relevance_score > result.hits[1].relevance_score


@pytest.mark.asyncio
async def test_metadata_and_segment_content_can_retrieve_a_record() -> None:
    document = get_demo_knowledge_documents()[0]
    linked = KnowledgeDocument.model_validate(
        {
            **document.model_dump(mode="python"),
            "catalogue_reference": {
                "service_id": "srv_demo_reference",
                "department_id": document.responsible_department_id,
            },
        }
    )
    engine = _engine([linked])

    service_result = await engine.retrieve(
        RetrievalRequest(
            query="srv_demo_reference",
            requested_language=SupportedLanguage.ENGLISH,
            mode=RetrievalMode.SYNTHETIC_DEMO,
            demo_context=True,
        )
    )
    segment_result = await engine.retrieve(
        RetrievalRequest(
            query="fictional GovSavi demonstration",
            requested_language=SupportedLanguage.ENGLISH,
            mode=RetrievalMode.SYNTHETIC_DEMO,
            demo_context=True,
        )
    )
    assert service_result.status is RetrievalStatus.FOUND
    assert segment_result.status is RetrievalStatus.FOUND


@pytest.mark.asyncio
async def test_curated_alias_matches_without_automatic_transliteration() -> None:
    engine = _engine(
        get_demo_knowledge_documents(),
        aliases={"civic explainer": ("fictional demonstration explanation",)},
    )
    result = await engine.retrieve(
        RetrievalRequest(
            query="civic explainer",
            requested_language=SupportedLanguage.ENGLISH,
            mode=RetrievalMode.SYNTHETIC_DEMO,
            demo_context=True,
        )
    )
    assert result.status is RetrievalStatus.FOUND


@pytest.mark.asyncio
async def test_language_fallback_is_explicit_and_uses_actual_segment_language() -> None:
    document = get_demo_knowledge_documents()[0]
    english_only = document.model_copy(update={"segments": (document.segments[0],)})
    result = await _engine([english_only]).retrieve(
        RetrievalRequest(
            query="fictional demonstration explanation",
            requested_language=SupportedLanguage.TAMIL,
            mode=RetrievalMode.SYNTHETIC_DEMO,
            demo_context=True,
        )
    )

    assert result.hits[0].content_language is SupportedLanguage.ENGLISH
    assert result.hits[0].requested_language is SupportedLanguage.TAMIL
    assert result.hits[0].language_fallback is True


@pytest.mark.asyncio
async def test_retrieval_is_deterministic_and_tie_breaks_by_stable_id() -> None:
    first = get_demo_knowledge_documents()[0]
    second = first.model_copy(update={"knowledge_id": "demo_knowledge_second"})
    request = RetrievalRequest(
        query="fictional demonstration explanation",
        requested_language=SupportedLanguage.ENGLISH,
        mode=RetrievalMode.SYNTHETIC_DEMO,
        demo_context=True,
    )
    engine = _engine([second, first])

    result1 = await engine.retrieve(request)
    result2 = await engine.retrieve(request)
    assert [hit.record_id for hit in result1.hits] == [
        "demo_knowledge_civic_example",
        "demo_knowledge_second",
    ]
    assert result1 == result2


@pytest.mark.asyncio
async def test_result_count_excerpt_and_total_content_are_bounded() -> None:
    base = get_demo_knowledge_documents()[0]
    records = [
        base.model_copy(
            update={
                "knowledge_id": f"demo_knowledge_long_{index:02d}",
                "segments": (
                    base.segments[0].model_copy(
                        update={"content": "fictional " + ("demo content " * 500)}
                    ),
                ),
            }
        )
        for index in range(12)
    ]
    result = await _engine(records).retrieve(
        RetrievalRequest(
            query="fictional",
            requested_language=SupportedLanguage.ENGLISH,
            mode=RetrievalMode.SYNTHETIC_DEMO,
            demo_context=True,
            result_limit=2,
            excerpt_limit=80,
        )
    )

    assert len(result.hits) == 2
    assert all(len(hit.excerpt) <= 80 for hit in result.hits)
    assert sum(len(hit.excerpt) for hit in result.hits) <= 4000


@pytest.mark.asyncio
async def test_empty_and_irrelevant_queries_return_typed_insufficient_information() -> None:
    engine = _engine(get_demo_knowledge_documents())
    for query in ("   ", "unrelated phrase with no match"):
        result = await engine.retrieve(
            RetrievalRequest(
                query=query,
                requested_language=SupportedLanguage.ENGLISH,
                mode=RetrievalMode.SYNTHETIC_DEMO,
                demo_context=True,
            )
        )
        assert result.status is RetrievalStatus.INSUFFICIENT_INFORMATION
        assert result.hits == ()


@pytest.mark.asyncio
async def test_factual_retrieval_requires_authorized_reviewed_knowledge() -> None:
    document = official_record()
    engine = _engine([document], demo_mode=False)
    result = await engine.retrieve(
        RetrievalRequest(
            query="Supplementary example",
            requested_language=SupportedLanguage.ENGLISH,
            mode=RetrievalMode.FACTUAL,
        )
    )
    assert result.status is RetrievalStatus.FOUND
    assert result.hits[0].classification is SourceClassification.VERIFIED_OFFICIAL
    assert result.hits[0].freshness is FreshnessStatus.CURRENT
    assert result.hits[0].is_synthetic_demo is False


@pytest.mark.asyncio
async def test_no_synthetic_to_factual_fallback_even_when_demo_mode_is_enabled() -> None:
    result = await _engine(get_demo_knowledge_documents(), demo_mode=True).retrieve(
        RetrievalRequest(
            query="fictional demonstration explanation",
            requested_language=SupportedLanguage.ENGLISH,
            mode=RetrievalMode.FACTUAL,
        )
    )
    assert result.status is RetrievalStatus.INSUFFICIENT_INFORMATION
    assert result.hits == ()


@pytest.mark.asyncio
async def test_catalogue_adapter_only_returns_explicit_synthetic_demo_content() -> None:
    repository = _synthetic_passport_catalogue()
    adapter = CatalogueAdapter(repository, _safety(demo_mode=True))
    synthetic = await adapter.candidates(
        query="passport",
        mode=RetrievalMode.SYNTHETIC_DEMO,
        demo_context=True,
        limit=5,
    )
    factual = await adapter.candidates(
        query="passport",
        mode=RetrievalMode.FACTUAL,
        demo_context=True,
        limit=5,
    )
    denied_demo = await adapter.candidates(
        query="passport",
        mode=RetrievalMode.SYNTHETIC_DEMO,
        demo_context=False,
        limit=5,
    )

    assert synthetic
    assert all(item.classification is VerificationStatus.SYNTHETIC_DEMO for item in synthetic)
    assert all(item.is_synthetic_demo for item in synthetic)
    assert all(item.content_version is None for item in synthetic)
    demo_labels = {
        SupportedLanguage.ENGLISH: "SYNTHETIC DEMONSTRATION",
        SupportedLanguage.SINHALA: "කල්පිත ආදර්ශ",
        SupportedLanguage.TAMIL: "கற்பனை மாதிரி",
    }
    assert all(item.content.startswith(demo_labels[item.content_language]) for item in synthetic)
    assert factual == []
    assert denied_demo == []


@pytest.mark.asyncio
async def test_catalogue_factual_records_are_excluded_without_review_and_version_metadata() -> None:
    catalogue = CatalogueAdapter(InMemoryCatalogRepository(), _safety(demo_mode=True))
    results = await catalogue.candidates(
        query="passport",
        mode=RetrievalMode.FACTUAL,
        demo_context=False,
    )
    assert results == []


@pytest.mark.asyncio
async def test_catalogue_results_preserve_sinhala_content_language_when_available() -> None:
    adapter = CatalogueAdapter(_synthetic_passport_catalogue(), _safety(demo_mode=True))
    candidates = await adapter.candidates(
        query="passport",
        mode=RetrievalMode.SYNTHETIC_DEMO,
        demo_context=True,
    )
    passport = next(item for item in candidates if item.section == "summary")
    assert passport.content_language in set(SupportedLanguage)
    if passport.content_language is SupportedLanguage.SINHALA:
        assert "ගමන්" in passport.content
