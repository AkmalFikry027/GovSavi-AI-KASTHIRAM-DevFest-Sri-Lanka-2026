"""One answer contract for typed questions and confirmed transcripts."""

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.modules.assistant.models import AssistantResponse, AssistantStatus
from app.shared.dependencies.assistant import get_assistant_service
from app.shared.schemas.domain import SupportedLanguage


def test_confirmed_transcript_uses_existing_govai_answer_route() -> None:
    application = create_app(Settings(_env_file=None, app_env="testing"))
    calls = []

    class FakeAssistant:
        async def answer(self, payload, *, context):  # type: ignore[no-untyped-def]
            calls.append((payload.question, payload.preferred_language, context))
            return AssistantResponse(
                answer="No verified information is available.",
                language=SupportedLanguage.TAMIL,
                status=AssistantStatus.INSUFFICIENT_INFORMATION,
                citations=(),
                limitations=("fixture",),
                is_demonstration=False,
            )

    application.dependency_overrides[get_assistant_service] = lambda: FakeAssistant()
    with TestClient(application) as client:
        response = client.post(
            "/api/v1/assistant/answers",
            json={
                "question": "Where can I find service information?",
                "preferred_language": "ta",
            },
        )
    assert response.status_code == 200
    assert calls[0][0] == "Where can I find service information?"
    assert calls[0][1] is SupportedLanguage.TAMIL
    assert response.json()["status"] == "insufficient_information"
    assert response.headers["cache-control"] == "no-store"
