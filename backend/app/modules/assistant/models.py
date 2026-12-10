"""Internal strict request and response contracts for grounded GovAI answers."""

from enum import StrEnum
from typing import Annotated

from pydantic import Field, StringConstraints

from app.modules.knowledge.enums import SourceClassification
from app.modules.knowledge.models import Identifier
from app.shared.schemas.domain import DomainModel, SupportedLanguage


class AssistantStatus(StrEnum):
    GROUNDED_ANSWER = "grounded_answer"
    SYNTHETIC_DEMONSTRATION = "synthetic_demonstration"
    INSUFFICIENT_INFORMATION = "insufficient_information"
    RETRIEVAL_UNAVAILABLE = "retrieval_unavailable"
    SENSITIVE_INPUT_REJECTED = "sensitive_input_rejected"
    UNSUPPORTED_REQUEST = "unsupported_request"
    PROVIDER_UNAVAILABLE = "provider_unavailable"
    INVALID_PROVIDER_RESPONSE = "invalid_provider_response"


class AssistantRequest(DomainModel):
    question: str = Field(strict=True, min_length=1, max_length=2000, repr=False)
    preferred_language: SupportedLanguage
    service_id: Identifier | None = None


class Citation(DomainModel):
    citation_id: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=32)]
    segment_id: Identifier
    knowledge_id: Identifier
    content_version: int = Field(ge=1)
    source_id: Identifier
    source_title: str = Field(min_length=1, max_length=240)
    source_url: str = Field(min_length=1, max_length=2048)
    verification_date: str
    content_language: SupportedLanguage
    requested_language: SupportedLanguage
    language_fallback: bool
    classification: SourceClassification
    is_synthetic_demo: bool


class AssistantResponse(DomainModel):
    answer: str = Field(max_length=4000, repr=False)
    language: SupportedLanguage
    status: AssistantStatus
    citations: tuple[Citation, ...] = Field(max_length=5)
    limitations: tuple[str, ...] = Field(max_length=8)
    is_demonstration: bool
    suggested_service_id: Identifier | None = None


class ProviderCitation(DomainModel):
    citation_id: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=32)]
    segment_id: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=32)]
    content_version: int = Field(ge=1)


class ProviderAnswer(DomainModel):
    answer: str = Field(strict=True, min_length=1, max_length=4000, repr=False)
    language: SupportedLanguage
    citations: tuple[ProviderCitation, ...] = Field(min_length=1, max_length=5)
    limitations: tuple[
        Annotated[str, StringConstraints(strict=True, min_length=1, max_length=240)], ...
    ] = Field(default=(), max_length=8)
