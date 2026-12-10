"""Public GovAI endpoint request, response, and cache-control contract."""

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.modules.assistant.models import AssistantResponse, AssistantStatus
from app.shared.dependencies.assistant import get_assistant_service
from app.shared.dependencies.authentication import optional_authentication


class StubAssistantService:
    async def answer(self, request, *, context):  # type: ignore[no-untyped-def]
        del context
        return AssistantResponse(
            answer="A safely bounded response.",
            language=request.preferred_language,
            status=AssistantStatus.INSUFFICIENT_INFORMATION,
            citations=(),
            limitations=(),
            is_demonstration=False,
        )


def _client() -> TestClient:
    application = create_app(Settings(_env_file=None, app_env="testing", demo_mode=True))
    application.dependency_overrides[get_assistant_service] = lambda: StubAssistantService()
    application.dependency_overrides[optional_authentication] = lambda: None
    return TestClient(application)


def test_guest_answer_uses_shared_schema_and_no_store_headers() -> None:
    with _client() as client:
        response = client.post(
            "/api/v1/assistant/answers",
            json={
                "question": "Can you explain this service?",
                "preferred_language": "si",
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["language"] == "si"
    assert body["status"] == "insufficient_information"
    assert body["suggested_service_id"] is None
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["pragma"] == "no-cache"


def test_invalid_language_or_extra_personal_fields_use_shared_safe_error_envelope() -> None:
    with _client() as client:
        invalid_language = client.post(
            "/api/v1/assistant/answers",
            json={"question": "service question", "preferred_language": "fr"},
        )
        extra_id = client.post(
            "/api/v1/assistant/answers",
            json={
                "question": "service question",
                "preferred_language": "en",
                "citizen_id": "synthetic-private-marker",
            },
        )

    assert invalid_language.status_code == 422
    assert invalid_language.json()["error"]["code"] == "INVALID_REQUEST"
    assert extra_id.status_code == 422
    assert extra_id.json()["error"]["code"] == "INVALID_REQUEST"
    assert "synthetic-private-marker" not in extra_id.text
