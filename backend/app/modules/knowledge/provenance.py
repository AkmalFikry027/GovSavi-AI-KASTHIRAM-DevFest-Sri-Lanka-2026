"""Review-content fingerprints; structural checks do not authenticate a publisher."""

import hashlib
import json
from typing import Any

from app.modules.knowledge.enums import SourceClassification
from app.modules.knowledge.models import KnowledgeDocument, SourceReference


def has_valid_provenance(source: SourceReference) -> bool:
    """Return whether provenance fields are structurally complete for official use."""
    evidence = source.verification_evidence
    return bool(
        source.classification is SourceClassification.VERIFIED_OFFICIAL
        and source.verified_at is not None
        and evidence is not None
        and evidence.source_id == source.source_id
        and evidence.reviewed_at == source.verified_at
    )


def knowledge_content_fingerprint(document: KnowledgeDocument) -> str:
    """Hash all retrieval-relevant content and provenance, excluding the evidence itself."""
    payload: dict[str, Any] = {
        "knowledge_id": document.knowledge_id,
        "schema_version": document.schema_version,
        "content_version": document.content_version,
        "topic": document.topic,
        "title": document.title.model_dump(mode="json"),
        "search_keywords": sorted(document.search_keywords),
        "responsible_department_id": document.responsible_department_id,
        "catalogue_reference": (
            document.catalogue_reference.model_dump(mode="json")
            if document.catalogue_reference is not None
            else None
        ),
        "classification": document.classification.value,
        "sources": [
            source.model_dump(mode="json", exclude={"verification_evidence"})
            for source in sorted(document.sources, key=lambda item: item.source_id)
        ],
        "segments": [
            {
                "segment_id": segment.segment_id,
                "language": segment.language.value,
                "content": segment.content,
                "source_ids": sorted(segment.source_ids),
            }
            for segment in sorted(document.segments, key=lambda item: item.segment_id)
        ],
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
