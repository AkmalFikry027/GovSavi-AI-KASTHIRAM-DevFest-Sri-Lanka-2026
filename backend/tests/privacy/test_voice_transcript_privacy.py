"""Sensitive synthetic transcripts never reach a GovAI answer request."""

import io
import wave
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.integrations.gemini.provider import get_gemini_provider
from app.main import create_app
from app.shared.dependencies.authentication import required_authentication


def _wav() -> bytes:
    output = io.BytesIO()
    with wave.open(output, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16000)
        audio.writeframes(b"\x00\x00" * 1600)
    return output.getvalue()


def test_sensitive_transcript_is_rejected_without_echoing_it() -> None:
    settings = Settings(
        _env_file=None, app_env="testing", voice_input_enabled=True, ai_provider_enabled=True
    )
    application = create_app(settings)

    class FakeGemini:
        async def transcribe_audio(self, audio: bytes) -> str:
            return "My email is private@example.test"

    application.dependency_overrides[required_authentication] = lambda: SimpleNamespace(
        firebase_uid="synthetic-user"
    )
    application.dependency_overrides[get_gemini_provider] = lambda: FakeGemini()
    with TestClient(application) as client:
        response = client.post(
            "/api/v1/voice/transcriptions",
            data={"consent_to_google_processing": "true", "language": "en"},
            files={"file": ("synthetic.wav", _wav(), "audio/wav")},
        )
    assert response.status_code == 400
    assert "private@example.test" not in response.text
