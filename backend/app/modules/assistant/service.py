"""Privacy-first, trust-filtered and citation-validated assistant orchestration."""

import asyncio
import json
import logging
import re
import time
from dataclasses import dataclass

from pydantic import ValidationError

from app.core.config import Settings
from app.core.logging import log_ai_operation_completion
from app.core.security.authorization import (
    AuthorizationContext,
    AuthorizationPolicy,
    Permission,
)
from app.core.security.safety_policy import SafetyPolicy
from app.modules.assistant.citations import validate_citations
from app.modules.assistant.models import (
    AssistantRequest,
    AssistantResponse,
    AssistantStatus,
    Citation,
    ProviderAnswer,
)
from app.modules.assistant.prompts import build_prompt
from app.modules.assistant.provider import (
    GenerationProvider,
    ProviderUnavailableError,
    TransientProviderError,
)
from app.modules.catalog.repository import CatalogRepository
from app.modules.knowledge.enums import RetrievalMode
from app.modules.knowledge.policy import Clock, utc_now
from app.modules.knowledge.repository import KnowledgeRepository
from app.modules.knowledge.retrieval import (
    MultilingualRetrievalEngine,
    RetrievalRequest,
    RetrievalStatus,
)
from app.modules.knowledge.review_registry import ReviewRegistry
from app.modules.privacy.ai_input import inspect_ai_question
from app.shared.schemas.domain import SupportedLanguage

logger = logging.getLogger("govsavi.assistant")


@dataclass(frozen=True, slots=True)
class AssistantExecutionContext:
    """Server-built authorization and demo context; never deserialize from a client request."""

    authorization: AuthorizationContext
    retrieval_mode: RetrievalMode = RetrievalMode.FACTUAL
    demonstration_authorized: bool = False


_INSUFFICIENT = {
    SupportedLanguage.ENGLISH: "I could not find current, verified information to answer that.",
    SupportedLanguage.SINHALA: "එයට පිළිතුරු දීමට වත්මන් සත්‍යාපිත තොරතුරු සොයාගත නොහැකි විය.",
    SupportedLanguage.TAMIL: "அதற்குப் பதிலளிக்க தற்போதைய சரிபார்க்கப்பட்ட தகவல் கிடைக்கவில்லை.",
}
_UNSUPPORTED = {
    SupportedLanguage.ENGLISH: "This request is not available.",
    SupportedLanguage.SINHALA: "මෙම ඉල්ලීම ලබාගත නොහැක.",
    SupportedLanguage.TAMIL: "இந்தக் கோரிக்கை கிடைக்கவில்லை.",
}
_PROVIDER_UNAVAILABLE = {
    SupportedLanguage.ENGLISH: (
        "The answer service is temporarily unavailable. Please try again later."
    ),
    SupportedLanguage.SINHALA: "පිළිතුරු සේවාව තාවකාලිකව ලබාගත නොහැක. කරුණාකර පසුව නැවත උත්සාහ කරන්න.",
    SupportedLanguage.TAMIL: "பதில் சேவை தற்காலிகமாக கிடைக்கவில்லை. பின்னர் மீண்டும் முயற்சிக்கவும்.",
}
_GENERAL_LIMITATION = {
    SupportedLanguage.ENGLISH: (
        "Supplementary information only. Confirm critical requirements with the responsible "
        "government office."
    ),
    SupportedLanguage.SINHALA: "මෙය අමතර තොරතුරු පමණි. වැදගත් අවශ්‍යතා අදාළ රාජ්‍ය කාර්යාලයෙන් තහවුරු කරගන්න.",
    SupportedLanguage.TAMIL: (
        "இது துணைத் தகவல் மட்டுமே. முக்கிய தேவைகளை தொடர்புடைய அரசாங்க அலுவலகத்தில் உறுதிப்படுத்தவும்."
    ),
}
_CRITICAL_UNAVAILABLE = {
    SupportedLanguage.ENGLISH: (
        "Verified information for this government requirement is unavailable. Please confirm it "
        "with the responsible government office."
    ),
    SupportedLanguage.SINHALA: (
        "මෙම රාජ්‍ය අවශ්‍යතාව පිළිබඳ සත්‍යාපිත තොරතුරු නොමැත. කරුණාකර අදාළ රාජ්‍ය කාර්යාලයෙන් තහවුරු කරගන්න."
    ),
    SupportedLanguage.TAMIL: (
        "இந்த அரசாங்கத் தேவைக்கான சரிபார்க்கப்பட்ட தகவல் கிடைக்கவில்லை. தொடர்புடைய அரசாங்க "
        "அலுவலகத்தில் உறுதிப்படுத்தவும்."
    ),
}
_RETRIEVAL_UNAVAILABLE = {
    SupportedLanguage.ENGLISH: (
        "Current service information could not be retrieved. Please try again later."
    ),
    SupportedLanguage.SINHALA: "වත්මන් සේවා තොරතුරු ලබාගත නොහැකි විය. කරුණාකර පසුව නැවත උත්සාහ කරන්න.",
    SupportedLanguage.TAMIL: "தற்போதைய சேவைத் தகவலைப் பெற முடியவில்லை. பின்னர் மீண்டும் முயற்சிக்கவும்.",
}
_DEMO_LABEL = {
    SupportedLanguage.ENGLISH: "SYNTHETIC DEMONSTRATION — NOT VERIFIED GOVERNMENT INFORMATION. ",
    SupportedLanguage.SINHALA: "කල්පිත ආදර්ශ තොරතුරු — සත්‍යාපිත රාජ්‍ය තොරතුරු නොවේ. ",
    SupportedLanguage.TAMIL: "கற்பனை மாதிரி — சரிபார்க்கப்பட்ட அரசாங்கத் தகவல் அல்ல. ",
}
_CRITICAL_QUESTION = re.compile(
    r"\b(fee|fees|cost|charge|price|amount|required documents|documents required|paperwork|"
    r"processing time|how long|deadline|eligib|qualif|application|apply|submit)\b|"
    r"ගාස්තු|අවශ්‍ය ලේඛන|ලේඛන|සැකසුම් කාලය|සුදුසුකම්|අයදුම්|ඉදිරිපත් කිරීම|"
    r"கட்டணம்|தேவையான ஆவணங்கள்|ஆவணங்கள்|செயலாக்க நேரம்|தகுதி|விண்ணப்ப|சமர்ப்பி",
    re.IGNORECASE,
)
_CRITICAL_CLAIM = re.compile(
    r"(?:\b(?:fee|fees|costs?|charges?|price|amount|eligibility|eligible|qualif|must submit|"
    r"required documents|paperwork|processing time|deadline|application|apply|submit|"
    r"will take|takes \d|within \d|approved by government)\b|"
    r"(?:රු\.?\s*\d|LKR\s*\d|Rs\.?\s*\d|ரூ\.?\s*\d)|"
    r"ගාස්තු|අවශ්‍ය ලේඛන|ලේඛන|සැකසුම් කාලය|සුදුසුකම්|අයදුම්|ඉදිරිපත් කිරීම|"
    r"கட்டணம்|தேவையான ஆவணங்கள்|ஆவணங்கள்|செயலாக்க நேரம்|தகுதி|விண்ணப்ப|சமர்ப்பி)",
    re.IGNORECASE,
)
_URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)


class AssistantService:
    def __init__(
        self,
        *,
        settings: Settings,
        safety_policy: SafetyPolicy,
        authorization_policy: AuthorizationPolicy,
        retrieval: MultilingualRetrievalEngine,
        repository: KnowledgeRepository,
        catalogue: CatalogRepository,
        review_registry: ReviewRegistry,
        provider: GenerationProvider,
        clock: Clock = utc_now,
        logger_override: logging.Logger | None = None,
    ) -> None:
        self._settings = settings
        self._safety = safety_policy
        self._authorization = authorization_policy
        self._retrieval = retrieval
        self._repository = repository
        self._catalogue = catalogue
        self._reviews = review_registry
        self._provider = provider
        self._clock = clock
        self._logger = logger_override or logger

    async def answer(
        self,
        request: AssistantRequest,
        *,
        context: AssistantExecutionContext,
    ) -> AssistantResponse:
        started = time.monotonic()
        invocations = 0
        retrieved_count = 0
        outcome = "denied"
        try:
            try:
                request = AssistantRequest.model_validate(request.model_dump(mode="python"))
            except Exception:
                outcome = "invalid_request"
                return _response(
                    AssistantStatus.UNSUPPORTED_REQUEST,
                    SupportedLanguage.ENGLISH,
                    _UNSUPPORTED[SupportedLanguage.ENGLISH],
                )
            decision = self._authorization.evaluate(
                context.authorization,
                Permission.AI_ASSISTANCE,
            )
            if not decision.allowed:
                return _response(
                    AssistantStatus.UNSUPPORTED_REQUEST,
                    request.preferred_language,
                    _UNSUPPORTED[request.preferred_language],
                )
            privacy = inspect_ai_question(
                request.question,
                maximum_length=self._settings.ai_max_question_length,
                language=request.preferred_language,
            )
            if not privacy.allowed:
                outcome = "privacy_rejected"
                return _response(
                    AssistantStatus.SENSITIVE_INPUT_REJECTED,
                    request.preferred_language,
                    privacy.safe_message or "Please rephrase without personal information.",
                    limitations=(privacy.reason.value,),
                )
            if context.retrieval_mode is RetrievalMode.SYNTHETIC_DEMO:
                if (
                    not context.demonstration_authorized
                    or not self._safety.evaluate("synthetic_knowledge_retrieval").permitted
                ):
                    return _response(
                        AssistantStatus.UNSUPPORTED_REQUEST,
                        request.preferred_language,
                        _UNSUPPORTED[request.preferred_language],
                    )
            elif context.demonstration_authorized:
                return _response(
                    AssistantStatus.UNSUPPORTED_REQUEST,
                    request.preferred_language,
                    _UNSUPPORTED[request.preferred_language],
                )

            question = privacy.normalized_question or ""
            if _CRITICAL_QUESTION.search(question):
                outcome = "critical_information_unavailable"
                return _response(
                    AssistantStatus.INSUFFICIENT_INFORMATION,
                    request.preferred_language,
                    _CRITICAL_UNAVAILABLE[request.preferred_language],
                    limitations=("verified_structured_catalogue_information_unavailable",),
                    demonstration=context.retrieval_mode is RetrievalMode.SYNTHETIC_DEMO,
                )

            try:
                retrieved = await self._retrieval.retrieve(
                    RetrievalRequest(
                        query=question,
                        requested_language=request.preferred_language,
                        mode=context.retrieval_mode,
                        demo_context=context.demonstration_authorized,
                        service_id=request.service_id,
                        result_limit=self._settings.ai_max_retrieved_segments,
                        excerpt_limit=min(1000, self._settings.ai_max_context_characters),
                    )
                )
            except Exception:
                outcome = "retrieval_unavailable"
                return _response(
                    AssistantStatus.RETRIEVAL_UNAVAILABLE,
                    request.preferred_language,
                    _RETRIEVAL_UNAVAILABLE[request.preferred_language],
                    limitations=("knowledge_retrieval_unavailable",),
                )
            retrieved_count = len(retrieved.hits)
            if retrieved.status is not RetrievalStatus.FOUND or not retrieved.hits:
                outcome = "insufficient_information"
                return _response(
                    AssistantStatus.INSUFFICIENT_INFORMATION,
                    request.preferred_language,
                    _INSUFFICIENT[request.preferred_language],
                    demonstration=context.retrieval_mode is RetrievalMode.SYNTHETIC_DEMO,
                )
            bundle = build_prompt(
                question=question,
                language=request.preferred_language,
                hits=retrieved.hits,
                max_segments=self._settings.ai_max_retrieved_segments,
                max_context_characters=self._settings.ai_max_context_characters,
            )
            if not bundle.sources:
                outcome = "insufficient_information"
                return _response(
                    AssistantStatus.INSUFFICIENT_INFORMATION,
                    request.preferred_language,
                    _INSUFFICIENT[request.preferred_language],
                    demonstration=context.retrieval_mode is RetrievalMode.SYNTHETIC_DEMO,
                )

            if not self._settings.ai_provider_enabled:
                outcome = "provider_disabled"
                return _response(
                    AssistantStatus.PROVIDER_UNAVAILABLE,
                    request.preferred_language,
                    _PROVIDER_UNAVAILABLE[request.preferred_language],
                )
            try:
                raw = await asyncio.wait_for(
                    self._invoke_provider(bundle.prompt),
                    timeout=self._settings.ai_provider_timeout_seconds,
                )
                invocations += 1
            except TransientProviderError:
                invocations += 1
                if self._settings.ai_transient_retry_count:
                    try:
                        raw = await asyncio.wait_for(
                            self._invoke_provider(bundle.prompt),
                            timeout=self._settings.ai_provider_timeout_seconds,
                        )
                        invocations += 1
                    except Exception:
                        outcome = "provider_unavailable"
                        return _provider_failure(request.preferred_language)
                else:
                    outcome = "provider_unavailable"
                    return _provider_failure(request.preferred_language)
            except (TimeoutError, ProviderUnavailableError):
                invocations += 1
                outcome = "provider_unavailable"
                return _provider_failure(request.preferred_language)

            try:
                if len(raw) > self._settings.ai_max_answer_length + 4000:
                    outcome = "invalid_provider_response"
                    return _response(
                        AssistantStatus.INVALID_PROVIDER_RESPONSE,
                        request.preferred_language,
                        _INSUFFICIENT[request.preferred_language],
                    )
                parsed_json = json.loads(raw)
                generated = ProviderAnswer.model_validate(parsed_json)
                if len(generated.answer) > self._settings.ai_max_answer_length:
                    outcome = "invalid_provider_response"
                    return _response(
                        AssistantStatus.INVALID_PROVIDER_RESPONSE,
                        request.preferred_language,
                        _INSUFFICIENT[request.preferred_language],
                    )
            except (json.JSONDecodeError, ValidationError, TypeError, ValueError):
                outcome = "invalid_provider_response"
                return _response(
                    AssistantStatus.INVALID_PROVIDER_RESPONSE,
                    request.preferred_language,
                    _INSUFFICIENT[request.preferred_language],
                )
            if _CRITICAL_CLAIM.search(generated.answer):
                outcome = "unsupported_critical_claim"
                return _response(
                    AssistantStatus.INSUFFICIENT_INFORMATION,
                    request.preferred_language,
                    _CRITICAL_UNAVAILABLE[request.preferred_language],
                    limitations=("unverified_critical_claim_rejected",),
                )
            generated_privacy = inspect_ai_question(
                generated.answer,
                maximum_length=self._settings.ai_max_answer_length,
                language=request.preferred_language,
            )
            if not generated_privacy.allowed or _URL.search(generated.answer):
                outcome = "invalid_provider_response"
                return _response(
                    AssistantStatus.INVALID_PROVIDER_RESPONSE,
                    request.preferred_language,
                    _INSUFFICIENT[request.preferred_language],
                )
            try:
                citations = await asyncio.to_thread(
                    validate_citations,
                    generated,
                    supplied_sources=bundle.sources,
                    repository=self._repository,
                    review_registry=self._reviews,
                    safety_policy=self._safety,
                    requested_language=request.preferred_language,
                    mode=context.retrieval_mode,
                    demo_authorized=context.demonstration_authorized,
                    clock=self._clock,
                )
            except Exception:
                outcome = "invalid_citations"
                return _response(
                    AssistantStatus.INVALID_PROVIDER_RESPONSE,
                    request.preferred_language,
                    _INSUFFICIENT[request.preferred_language],
                )
            is_demo = context.retrieval_mode is RetrievalMode.SYNTHETIC_DEMO
            answer_text = generated.answer.strip()
            if is_demo:
                answer_text = _DEMO_LABEL[request.preferred_language] + answer_text
            if len(answer_text) > 4000:
                outcome = "invalid_provider_response"
                return _response(
                    AssistantStatus.INVALID_PROVIDER_RESPONSE,
                    request.preferred_language,
                    _INSUFFICIENT[request.preferred_language],
                )
            outcome = "synthetic_answer" if is_demo else "grounded_answer"
            return AssistantResponse(
                answer=answer_text,
                language=request.preferred_language,
                status=(
                    AssistantStatus.SYNTHETIC_DEMONSTRATION
                    if is_demo
                    else AssistantStatus.GROUNDED_ANSWER
                ),
                citations=citations,
                limitations=(_GENERAL_LIMITATION[request.preferred_language],),
                is_demonstration=is_demo,
                suggested_service_id=await self._suggested_service_id(citations),
            )
        finally:
            log_ai_operation_completion(
                self._logger,
                outcome=outcome,
                duration_ms=(time.monotonic() - started) * 1000,
                retrieved_segment_count=retrieved_count,
                provider_invocation_count=invocations,
            )

    async def _invoke_provider(self, prompt: str) -> str:
        try:
            return await self._provider.generate(prompt)
        except (TransientProviderError, ProviderUnavailableError):
            raise
        except Exception:
            raise ProviderUnavailableError() from None

    async def _suggested_service_id(self, citations: tuple[Citation, ...]) -> str | None:
        """Derive an optional service link only from cited, published catalogue references."""
        service_ids: set[str] = set()
        for citation in citations:
            try:
                document = await asyncio.to_thread(
                    self._repository.get_by_id, citation.knowledge_id
                )
            except Exception:
                return None
            reference = document.catalogue_reference if document is not None else None
            if reference is None or reference.service_id is None:
                return None
            service_ids.add(reference.service_id)

        if len(service_ids) != 1:
            return None
        service_id = next(iter(service_ids))
        try:
            service = await self._catalogue.get_service(service_id)
        except Exception:
            # Service navigation is optional; a catalogue outage must not invalidate a safe answer.
            return None
        if service is None or not service.is_published:
            return None
        return service_id


def _provider_failure(language: SupportedLanguage) -> AssistantResponse:
    return _response(
        AssistantStatus.PROVIDER_UNAVAILABLE,
        language,
        _PROVIDER_UNAVAILABLE[language],
        limitations=("answer_provider_unavailable",),
    )


def _response(
    status: AssistantStatus,
    language: SupportedLanguage,
    answer: str,
    *,
    limitations: tuple[str, ...] = (),
    demonstration: bool = False,
) -> AssistantResponse:
    if demonstration:
        answer = _DEMO_LABEL[language] + answer
    return AssistantResponse(
        answer=answer,
        language=language,
        status=status,
        citations=(),
        limitations=limitations,
        is_demonstration=demonstration,
    )
