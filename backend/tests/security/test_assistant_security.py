"""Security boundary checks for assistant request and output contracts."""

import json

import pytest
from pydantic import ValidationError

from app.modules.assistant.models import AssistantRequest, ProviderAnswer


def test_client_cannot_enable_demonstration_mode_in_request_schema() -> None:
    with pytest.raises(ValidationError) as error:
        AssistantRequest.model_validate(
            {
                "question": "service overview",
                "preferred_language": "en",
                "demonstration_authorized": True,
            }
        )

    assert "demonstration_authorized" in str(error.value)
    assert "service overview" not in str(error.value)


@pytest.mark.parametrize(
    "provider_value",
    [
        {
            "answer": "Explanation.",
            "language": "en",
            "citations": [{"citation_id": "c1", "segment_id": "s1", "content_version": 1}],
            "source_url": "https://fabricated.example.invalid",
        },
        {
            "answer": "Explanation.",
            "language": "en",
            "citations": [],
        },
        {
            "answer": "Explanation.",
            "language": "en",
            "citations": [
                {
                    "citation_id": "c1",
                    "segment_id": "s1",
                    "content_version": 1,
                    "tool_call": "firestore.read",
                }
            ],
        },
    ],
)
def test_provider_schema_rejects_urls_tools_and_missing_citations(
    provider_value: dict[str, object],
) -> None:
    raw = json.dumps(provider_value)
    with pytest.raises(ValidationError):
        ProviderAnswer.model_validate_json(raw)
