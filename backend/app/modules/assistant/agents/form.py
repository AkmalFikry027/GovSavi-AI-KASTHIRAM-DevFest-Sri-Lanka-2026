"""Form actions require teammate-owned authentication and form services."""
from typing import Protocol

from app.modules.assistant.providers.gemini import GeminiProvider
from app.modules.assistant.schemas import FieldCandidate


class FormIntegration(Protocol):
    async def get_owned_context(self, user_id: str, application_id: str) -> dict: ...
    async def propose_answer(self, context: dict, text: str) -> dict: ...
    async def save_confirmed_answer(self, user_id: str, application_id: str,
        field_id: str, value: str, expected_version: int) -> dict: ...


async def propose_current_answer(context: dict, answer: str,
                                 provider: GeminiProvider) -> FieldCandidate:
    """Caller must obtain context from FormIntegration.get_owned_context first."""
    field = context["current_field"]
    candidate = await provider.extract_field_candidate(answer, field["id"],
        field["label"], field["input_type"])
    if candidate.field_id != field["id"]:
        raise ValueError("Candidate field mismatch")
    return candidate
