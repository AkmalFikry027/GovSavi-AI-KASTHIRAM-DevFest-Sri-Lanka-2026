"""The multipart parser never receives an oversized voice body."""

import json

import pytest

from app.core.config import Settings
from app.middleware.voice_body_limit import VoiceBodyLimitMiddleware


@pytest.mark.asyncio
async def test_chunked_body_is_rejected_before_downstream_app() -> None:
    called = False

    async def downstream(scope, receive, send):  # type: ignore[no-untyped-def]
        nonlocal called
        called = True

    settings = Settings(_env_file=None, voice_max_upload_size_mb=1)
    guard = VoiceBodyLimitMiddleware(downstream, settings)
    chunks = iter(
        [
            {"type": "http.request", "body": b"a" * 700000, "more_body": True},
            {"type": "http.request", "body": b"b" * 400000, "more_body": False},
        ]
    )

    async def receive():  # type: ignore[no-untyped-def]
        return next(chunks)

    sent = []

    async def send(message):  # type: ignore[no-untyped-def]
        sent.append(message)

    await guard(
        {"type": "http", "path": "/api/v1/voice/transcriptions", "headers": []}, receive, send
    )
    assert not called
    assert sent[0]["status"] == 413
    assert json.loads(sent[1]["body"])["error"]["code"] == "PAYLOAD_TOO_LARGE"


@pytest.mark.asyncio
async def test_valid_body_reaches_downstream_unchanged() -> None:
    received = []

    async def downstream(scope, receive, send):  # type: ignore[no-untyped-def]
        received.append(await receive())

    guard = VoiceBodyLimitMiddleware(downstream, Settings(_env_file=None))

    async def receive():  # type: ignore[no-untyped-def]
        return {"type": "http.request", "body": b"small", "more_body": False}

    async def send(message):  # type: ignore[no-untyped-def]
        raise AssertionError("No response should be sent by the guard")

    await guard(
        {"type": "http", "path": "/api/v1/voice/transcriptions", "headers": []}, receive, send
    )
    assert received == [{"type": "http.request", "body": b"small", "more_body": False}]


@pytest.mark.asyncio
async def test_assistant_json_is_bounded_before_parsing() -> None:
    called = False

    async def downstream(scope, receive, send):  # type: ignore[no-untyped-def]
        nonlocal called
        called = True

    guard = VoiceBodyLimitMiddleware(downstream, Settings(_env_file=None))

    async def receive():  # type: ignore[no-untyped-def]
        return {"type": "http.request", "body": b"x" * 16385, "more_body": False}

    sent = []

    async def send(message):  # type: ignore[no-untyped-def]
        sent.append(message)

    await guard(
        {"type": "http", "path": "/api/v1/assistant/answers", "headers": []},
        receive,
        send,
    )
    assert not called
    assert sent[0]["status"] == 413
