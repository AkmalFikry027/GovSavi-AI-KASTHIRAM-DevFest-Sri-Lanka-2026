"""Trust-filtered, bounded multilingual retrieval for knowledge and catalogue content."""

import asyncio
import unicodedata
from collections.abc import Mapping, Sequence
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from app.core.security.safety_policy import SafetyPolicy
from app.modules.knowledge.catalog_adapter import CatalogueAdapter, CatalogueCandidate
from app.modules.knowledge.enums import (
    FreshnessStatus,
    PublicationState,
    RetrievalMode,
    SourceClassification,
)
from app.modules.knowledge.models import Identifier, KnowledgeDocument
from app.modules.knowledge.policy import Clock, assess_source_trust, utc_now
from app.modules.knowledge.repository import (
    MAX_KNOWLEDGE_CANDIDATES,
    KnowledgeCandidateQuery,
    KnowledgeRepository,
)
from app.modules.knowledge.review_registry import ReviewRegistry
from app.shared.schemas.domain import DomainModel, PositiveVersion, SupportedLanguage

MAX_RESULT_COUNT = 10
MAX_EXCERPT_LENGTH = 1000
MAX_TOTAL_EXCERPT_LENGTH = 4000
_GENERIC_QUERY_TOKENS = frozenset(
    {
        "a",
        "an",
        "the",
        "is",
        "are",
        "no",
        "of",
        "for",
        "to",
        "with",
        "and",
        "i",
        "my",
        "me",
        "how",
        "do",
        "about",
        "please",
    }
)
StableResultIdentifier = Annotated[
    str,
    StringConstraints(strict=True, min_length=3, max_length=192, pattern=r"^[a-z0-9][a-z0-9_-]*$"),
]


class RetrievalStatus(StrEnum):
    FOUND = "found"
    INSUFFICIENT_INFORMATION = "insufficient_information"


class RetrievalRequest(DomainModel):
    """Internal bounded search request; queries are not persisted or logged here."""

    query: str = Field(strict=True, min_length=1, max_length=500, repr=False)
    requested_language: SupportedLanguage
    mode: RetrievalMode
    demo_context: bool = False
    service_id: Identifier | None = None
    department_id: Identifier | None = None
    result_limit: int = Field(default=5, ge=1, le=MAX_RESULT_COUNT)
    excerpt_limit: int = Field(default=600, ge=80, le=MAX_EXCERPT_LENGTH)


class RetrievalHit(DomainModel):
    """Safe internal result contract with provenance and truthful language labeling."""

    record_type: Literal["knowledge", "catalogue"]
    record_id: StableResultIdentifier
    segment_id: StableResultIdentifier
    content_version: PositiveVersion | None
    source_reference_ids: tuple[StableResultIdentifier, ...]
    content_language: SupportedLanguage
    requested_language: SupportedLanguage
    language_fallback: bool
    relevance_score: int = Field(ge=0, le=1000)
    classification: SourceClassification
    freshness: FreshnessStatus
    is_synthetic_demo: bool
    excerpt: str = Field(strict=True, min_length=1, max_length=MAX_EXCERPT_LENGTH, repr=False)


class RetrievalResult(DomainModel):
    status: RetrievalStatus
    requested_language: SupportedLanguage
    mode: RetrievalMode
    hits: tuple[RetrievalHit, ...] = Field(max_length=MAX_RESULT_COUNT)


class MultilingualRetrievalEngine:
    """Rank only trust-eligible records with deterministic Unicode-aware scoring."""

    def __init__(
        self,
        *,
        repository: KnowledgeRepository,
        review_registry: ReviewRegistry,
        safety_policy: SafetyPolicy,
        catalogue_adapter: CatalogueAdapter | None = None,
        curated_aliases: Mapping[str, Sequence[str]] | None = None,
        clock: Clock = utc_now,
    ) -> None:
        self._repository = repository
        self._review_registry = review_registry
        self._safety_policy = safety_policy
        self._catalogue_adapter = catalogue_adapter
        self._aliases = {
            normalize_text(key): tuple(normalize_text(alias) for alias in values)
            for key, values in (curated_aliases or {}).items()
        }
        self._clock = clock

    async def retrieve(self, request: RetrievalRequest) -> RetrievalResult:
        query_forms = self._query_forms(request.query)
        if not query_forms:
            return self._empty(request)

        repository_query = KnowledgeCandidateQuery(
            retrieval_mode=request.mode,
            service_id=request.service_id,
            department_id=request.department_id,
            publication_state=PublicationState.PUBLISHED,
            candidate_limit=MAX_KNOWLEDGE_CANDIDATES,
        )
        knowledge_hits: list[RetrievalHit] = []
        documents = await asyncio.to_thread(self._repository.list_candidates, repository_query)
        for document in documents:
            decision = await asyncio.to_thread(
                assess_source_trust,
                document,
                requested_mode=request.mode,
                safety_policy=self._safety_policy,
                review_registry=self._review_registry,
                demo_context=request.demo_context,
                clock=self._clock,
            )
            if not decision.eligible:
                continue
            hit = self._rank_document(document, request, query_forms)
            if hit is not None:
                knowledge_hits.append(hit)

        catalogue_hits: list[RetrievalHit] = []
        if self._catalogue_adapter is not None:
            catalogue_candidates = await self._catalogue_adapter.candidates(
                query=" ".join(query_forms),
                mode=request.mode,
                demo_context=request.demo_context,
                service_id=request.service_id,
                department_id=request.department_id,
                limit=MAX_KNOWLEDGE_CANDIDATES,
            )
            for candidate in catalogue_candidates:
                hit = self._rank_catalogue_candidate(candidate, request, query_forms)
                if hit is not None:
                    catalogue_hits.append(hit)

        ranked = sorted(
            (*knowledge_hits, *catalogue_hits),
            key=lambda hit: (-hit.relevance_score, hit.record_id, hit.segment_id),
        )
        selected: list[RetrievalHit] = []
        total_length = 0
        for hit in ranked:
            if len(selected) >= request.result_limit:
                break
            excerpt = _bounded_excerpt(hit.excerpt, request.excerpt_limit)
            if total_length + len(excerpt) > MAX_TOTAL_EXCERPT_LENGTH:
                remaining = MAX_TOTAL_EXCERPT_LENGTH - total_length
                if remaining < 1:
                    break
                excerpt = _bounded_excerpt(excerpt, remaining)
            selected.append(hit.model_copy(update={"excerpt": excerpt}))
            total_length += len(excerpt)

        return RetrievalResult(
            status=(
                RetrievalStatus.FOUND if selected else RetrievalStatus.INSUFFICIENT_INFORMATION
            ),
            requested_language=request.requested_language,
            mode=request.mode,
            hits=tuple(selected),
        )

    def _query_forms(self, query: str) -> tuple[str, ...]:
        normalized = normalize_text(query)
        if not normalized or not set(tokenize(normalized)) - _GENERIC_QUERY_TOKENS:
            return ()
        forms = {normalized}
        for alias, expansions in self._aliases.items():
            if alias == normalized or alias in tokenize(normalized):
                forms.update(expansions)
        return tuple(sorted(form for form in forms if form))

    def _rank_document(
        self,
        document: KnowledgeDocument,
        request: RetrievalRequest,
        query_forms: tuple[str, ...],
    ) -> RetrievalHit | None:
        title_values = tuple(
            value for value in (document.title.en, document.title.si, document.title.ta) if value
        )
        base_score = _field_score(
            query_forms,
            titles=title_values,
            keywords=document.search_keywords,
            metadata=(
                document.knowledge_id,
                document.topic,
                document.responsible_department_id,
                document.catalogue_reference.service_id or ""
                if document.catalogue_reference is not None
                else "",
                document.catalogue_reference.department_id
                if document.catalogue_reference is not None
                else "",
            ),
        )
        segment_scores = {
            segment.segment_id: _content_score(query_forms, segment.content)
            for segment in document.segments
        }
        top_segment_score = max(segment_scores.values(), default=0)
        if base_score == 0 and top_segment_score == 0:
            return None

        requested_segments = [
            segment
            for segment in document.segments
            if segment.language is request.requested_language
        ]
        if requested_segments:
            segment = sorted(
                requested_segments,
                key=lambda item: (-segment_scores[item.segment_id], item.segment_id),
            )[0]
            language_bonus = 25
        else:
            segment = sorted(
                document.segments,
                key=lambda item: (
                    -segment_scores[item.segment_id],
                    item.language.value,
                    item.segment_id,
                ),
            )[0]
            language_bonus = 0
        score = min(1000, base_score + top_segment_score + language_bonus)
        return RetrievalHit(
            record_type="knowledge",
            record_id=document.knowledge_id,
            segment_id=segment.segment_id,
            content_version=document.content_version,
            source_reference_ids=segment.source_ids,
            content_language=segment.language,
            requested_language=request.requested_language,
            language_fallback=segment.language is not request.requested_language,
            relevance_score=score,
            classification=document.classification,
            freshness=FreshnessStatus.CURRENT
            if document.classification is SourceClassification.VERIFIED_OFFICIAL
            else FreshnessStatus.UNKNOWN,
            is_synthetic_demo=document.classification is SourceClassification.SYNTHETIC_DEMO,
            excerpt=_bounded_excerpt(segment.content, request.excerpt_limit),
        )

    def _rank_catalogue_candidate(
        self,
        candidate: CatalogueCandidate,
        request: RetrievalRequest,
        query_forms: tuple[str, ...],
    ) -> RetrievalHit | None:
        score = _field_score(
            query_forms,
            titles=(candidate.title,),
            keywords=(),
            metadata=candidate.matching_fields,
        )
        content_score = _content_score(query_forms, candidate.content)
        score += content_score
        if score == 0:
            return None
        if candidate.content_language is request.requested_language:
            score += 25
        return RetrievalHit(
            record_type="catalogue",
            record_id=candidate.service_id,
            segment_id=candidate.segment_id,
            content_version=None,
            source_reference_ids=candidate.source_ids,
            content_language=candidate.content_language,
            requested_language=request.requested_language,
            language_fallback=candidate.content_language is not request.requested_language,
            relevance_score=min(score, 1000),
            classification=candidate.classification,
            freshness=FreshnessStatus.UNKNOWN,
            is_synthetic_demo=candidate.is_synthetic_demo,
            excerpt=_bounded_excerpt(candidate.content, request.excerpt_limit),
        )

    @staticmethod
    def _empty(request: RetrievalRequest) -> RetrievalResult:
        return RetrievalResult(
            status=RetrievalStatus.INSUFFICIENT_INFORMATION,
            requested_language=request.requested_language,
            mode=request.mode,
            hits=(),
        )


def normalize_text(value: str) -> str:
    """Canonical Unicode NFC, case-fold, and collapse whitespace without dropping marks."""
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def tokenize(value: str) -> tuple[str, ...]:
    """Split on Unicode punctuation/space while retaining letters, numbers, and marks."""
    normalized = normalize_text(value)
    parts: list[str] = []
    current: list[str] = []
    for character in normalized:
        category = unicodedata.category(character)
        if character.isspace() or category.startswith("P"):
            if current:
                parts.append("".join(current))
                current = []
        else:
            current.append(character)
    if current:
        parts.append("".join(current))
    return tuple(parts)


def _field_score(
    query_forms: tuple[str, ...],
    *,
    titles: Sequence[str],
    keywords: Sequence[str],
    metadata: Sequence[str],
) -> int:
    normalized_titles = tuple(normalize_text(value) for value in titles if value)
    normalized_keywords = tuple(normalize_text(value) for value in keywords if value)
    normalized_metadata = tuple(normalize_text(value) for value in metadata if value)
    score = 0
    query_tokens = {
        token for form in query_forms for token in tokenize(form)
    } - _GENERIC_QUERY_TOKENS
    for form in query_forms:
        if form in normalized_titles:
            score = max(score, 120)
        elif any(form in title for title in normalized_titles):
            score = max(score, 90)
        if form in normalized_keywords:
            score = max(score, 85)
        elif any(form in keyword for keyword in normalized_keywords):
            score = max(score, 60)
        if form in normalized_metadata:
            score = max(score, 25)
    if query_tokens:
        searchable_tokens = {
            token
            for value in (*normalized_titles, *normalized_keywords, *normalized_metadata)
            for token in tokenize(value)
        }
        score = max(score, min(40, len(query_tokens & searchable_tokens) * 12))
    return score


def _content_score(query_forms: tuple[str, ...], content: str) -> int:
    normalized_content = normalize_text(content)
    score = 0
    for form in query_forms:
        if normalized_content == form:
            score = max(score, 80)
        elif form in normalized_content:
            score = max(score, 55)
    query_tokens = {
        token for form in query_forms for token in tokenize(form)
    } - _GENERIC_QUERY_TOKENS
    content_tokens = set(tokenize(normalized_content))
    if query_tokens:
        score = max(score, min(32, len(query_tokens & content_tokens) * 8))
    return score


def _bounded_excerpt(content: str, maximum: int) -> str:
    normalized = unicodedata.normalize("NFC", " ".join(content.split()))
    if len(normalized) <= maximum:
        return normalized
    cutoff = max(0, maximum)
    if cutoff < len(normalized) and unicodedata.category(normalized[cutoff]).startswith("M"):
        cutoff -= 1
        while cutoff > 0 and unicodedata.category(normalized[cutoff]).startswith("M"):
            cutoff -= 1
    excerpt = normalized[:cutoff].rstrip()
    return excerpt or normalized[:maximum]
