"""Resolve model-proposed opaque citation references from current trusted records."""

from collections.abc import Mapping
from datetime import UTC

from app.core.security.safety_policy import SafetyPolicy
from app.modules.assistant.models import Citation, ProviderAnswer
from app.modules.assistant.prompts import PromptSource
from app.modules.knowledge.enums import RetrievalMode, SourceClassification
from app.modules.knowledge.policy import Clock, assess_source_trust, utc_now
from app.modules.knowledge.repository import KnowledgeRepository
from app.modules.knowledge.review_registry import ReviewRegistry
from app.shared.schemas.domain import SupportedLanguage


class CitationValidationError(ValueError):
    """Safe invalid citation response; deliberately carries no provider text."""

    def __init__(self) -> None:
        super().__init__("The generated answer could not be safely grounded")


def validate_citations(
    answer: ProviderAnswer,
    *,
    supplied_sources: tuple[PromptSource, ...],
    repository: KnowledgeRepository,
    review_registry: ReviewRegistry,
    safety_policy: SafetyPolicy,
    requested_language: SupportedLanguage,
    mode: RetrievalMode,
    demo_authorized: bool,
    clock: Clock = utc_now,
) -> tuple[Citation, ...]:
    """Validate every citation against the exact current prompt and trust registry state."""
    source_map: Mapping[str, PromptSource] = {item.citation_id: item for item in supplied_sources}
    if not answer.citations:
        raise CitationValidationError()
    citations: list[Citation] = []
    seen: set[tuple[str, str]] = set()
    for proposed in answer.citations:
        prompt_source = source_map.get(proposed.citation_id)
        if (
            prompt_source is None
            or prompt_source.provider_segment_ref != proposed.segment_id
            or prompt_source.content_version != proposed.content_version
        ):
            raise CitationValidationError()
        document = repository.get_by_id(prompt_source.record_id)
        if document is None or document.content_version != prompt_source.content_version:
            raise CitationValidationError()
        segment = next(
            (item for item in document.segments if item.segment_id == prompt_source.segment_id),
            None,
        )
        source = next(
            (item for item in document.sources if item.source_id == prompt_source.source_id), None
        )
        if segment is None or source is None or prompt_source.source_id not in segment.source_ids:
            raise CitationValidationError()
        decision = assess_source_trust(
            document,
            requested_mode=mode,
            safety_policy=safety_policy,
            review_registry=review_registry,
            demo_context=demo_authorized,
            clock=clock,
        )
        if not decision.eligible or source.classification is not decision.classification:
            raise CitationValidationError()
        if (
            mode is RetrievalMode.FACTUAL
            and source.classification is not SourceClassification.VERIFIED_OFFICIAL
        ):
            raise CitationValidationError()
        if mode is RetrievalMode.SYNTHETIC_DEMO and not demo_authorized:
            raise CitationValidationError()
        identity = (document.knowledge_id, segment.segment_id)
        if identity in seen:
            continue
        seen.add(identity)
        citations.append(
            Citation(
                citation_id=proposed.citation_id,
                segment_id=segment.segment_id,
                knowledge_id=document.knowledge_id,
                content_version=document.content_version,
                source_id=source.source_id,
                source_title=source.title,
                source_url=source.url,
                verification_date=(
                    source.verified_at.astimezone(UTC).date().isoformat()
                    if source.verified_at
                    else "unavailable"
                ),
                content_language=segment.language,
                requested_language=requested_language,
                language_fallback=segment.language is not requested_language,
                classification=source.classification,
                is_synthetic_demo=source.classification is SourceClassification.SYNTHETIC_DEMO,
            )
        )
    if not citations or (
        mode is RetrievalMode.FACTUAL and any(c.is_synthetic_demo for c in citations)
    ):
        raise CitationValidationError()
    if answer.language is not requested_language:
        # Keep the requested language stable; generated language mismatch is not delivered.
        raise CitationValidationError()
    return tuple(citations)
