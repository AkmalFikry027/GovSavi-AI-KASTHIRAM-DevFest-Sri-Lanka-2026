"""Clearly synthetic multilingual knowledge records for isolated tests and demos."""

from datetime import UTC, datetime

from app.modules.catalog.models import MultilingualText
from app.modules.knowledge.enums import PublicationState, SourceClassification
from app.modules.knowledge.models import (
    KnowledgeContentSegment,
    KnowledgeDocument,
    KnowledgePublicationMetadata,
    SourceReference,
)
from app.shared.schemas.domain import SupportedLanguage

_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def get_demo_knowledge_documents() -> list[KnowledgeDocument]:
    """Return one fictional explanatory record in English, Sinhala, and Tamil."""
    examples = (
        ("en", "This is a fictional GovSavi demonstration explanation."),
        ("si", "මෙය GovSavi සඳහා වූ ප්‍රබන්ධ ආදර්ශ පැහැදිලි කිරීමකි."),
        ("ta", "இது GovSavi-க்கான கற்பனை மாதிரி விளக்கமாகும்."),
    )
    return [
        KnowledgeDocument(
            knowledge_id="demo_knowledge_civic_example",
            schema_version=1,
            content_version=1,
            topic="demo_explanation",
            title=MultilingualText(
                en="Fictional demonstration explanation",
                si="ප්‍රබන්ධ ආදර්ශ පැහැදිලි කිරීම",
                ta="கற்பனை மாதிரி விளக்கம்",
            ),
            search_keywords=("fictional", "demo", "ආදර්ශ", "மாதிரி"),
            responsible_department_id="dept_demo_civic_guide",
            classification=SourceClassification.SYNTHETIC_DEMO,
            sources=(
                SourceReference(
                    source_id="source_demo_civic_example",
                    title="Synthetic GovSavi demonstration source",
                    url="https://sources.example.invalid/govsavi/demo",
                    classification=SourceClassification.SYNTHETIC_DEMO,
                ),
            ),
            segments=tuple(
                KnowledgeContentSegment(
                    segment_id=f"demo_civic_example_{language}",
                    language=SupportedLanguage(language),
                    content=content,
                    source_ids=("source_demo_civic_example",),
                )
                for language, content in examples
            ),
            publication=KnowledgePublicationMetadata(
                state=PublicationState.PUBLISHED,
                published_at=_NOW,
            ),
            created_at=_NOW,
            updated_at=_NOW,
        )
    ]
