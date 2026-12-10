"""Clearly synthetic multilingual knowledge records for isolated tests and demos."""

from datetime import UTC, datetime

from app.modules.catalog.models import MultilingualText
from app.modules.knowledge.enums import PublicationState, SourceClassification
from app.modules.knowledge.models import (
    KnowledgeCatalogReference,
    KnowledgeContentSegment,
    KnowledgeDocument,
    KnowledgePublicationMetadata,
    SourceReference,
)
from app.shared.schemas.domain import SupportedLanguage

_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def get_demo_knowledge_documents() -> list[KnowledgeDocument]:
    """Return fictional explanatory records in English, Sinhala, and Tamil."""
    examples = (
        ("en", "This is a fictional GovSavi demonstration explanation."),
        ("si", "මෙය GovSavi සඳහා වූ ප්‍රබන්ධ ආදර්ශ පැහැදිලි කිරීමකි."),
        ("ta", "இது GovSavi-க்கான கற்பனை மாதிரி விளக்கமாகும்."),
    )
    birth_examples = (
        (
            "en",
            "This fictional birth-certificate guide is only a GovSavi demonstration. "
            "No official instructions are represented here. "
            "Please confirm current requirements with the Registrar General's Department.",
        ),
        (
            "si",
            "මෙම ප්‍රබන්ධ උප්පැන්න සහතික මාර්ගෝපදේශය GovSavi ආදර්ශයක් පමණි. "
            "මෙහි නිල උපදෙස් ඇතුළත් නොවේ. "
            "වත්මන් අවශ්‍යතා රෙජිස්ට්‍රාර් ජනරාල් දෙපාර්තමේන්තුවෙන් තහවුරු කරගන්න.",
        ),
        (
            "ta",
            "இந்த கற்பனையான பிறப்புச் சான்றிதழ் வழிகாட்டி GovSavi மாதிரி மட்டுமே. "
            "இதில் அதிகாரப்பூர்வ அறிவுறுத்தல்கள் இல்லை. "
            "தற்போதைய தேவைகளை பதிவாளர் நாயகம் திணைக்களத்திடம் உறுதிப்படுத்தவும்.",
        ),
    )
    common = KnowledgeDocument(
        knowledge_id="demo_knowledge_birth_certificate",
        schema_version=1,
        content_version=1,
        topic="demo_birth_certificate_guidance",
        title=MultilingualText(
            en="Fictional birth-certificate demonstration",
            si="ප්‍රබන්ධ උප්පැන්න සහතික ආදර්ශය",
            ta="கற்பனையான பிறப்புச் சான்றிதழ் மாதிரி",
        ),
        search_keywords=(
            "birth certificate",
            "birth",
            "certificate",
            "උප්පැන්න",
            "பிறப்புச் சான்றிதழ்",
        ),
        responsible_department_id="dept_registrar_general",
        catalogue_reference=KnowledgeCatalogReference(
            service_id="srv_birth_certificate_copy",
            department_id="dept_registrar_general",
        ),
        classification=SourceClassification.SYNTHETIC_DEMO,
        sources=(
            SourceReference(
                source_id="source_demo_birth_certificate",
                title="Fictional GovSavi birth-certificate demonstration",
                url="https://sources.example.invalid/govsavi/birth-certificate-demo",
                classification=SourceClassification.SYNTHETIC_DEMO,
            ),
        ),
        segments=tuple(
            KnowledgeContentSegment(
                segment_id=f"demo_birth_certificate_{language}",
                language=SupportedLanguage(language),
                content=content,
                source_ids=("source_demo_birth_certificate",),
            )
            for language, content in birth_examples
        ),
        publication=KnowledgePublicationMetadata(
            state=PublicationState.PUBLISHED,
            published_at=_NOW,
        ),
        created_at=_NOW,
        updated_at=_NOW,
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
        ),
        common,
    ]
