"""Tests for request correlation and privacy-safe structured logging."""

import asyncio
import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.logging import (
    configure_logging,
    current_request_id,
    install_uvicorn_access_log_filter,
    log_request_completion,
)
from app.main import create_app
from app.middleware import RequestCorrelationMiddleware

SENSITIVE_MARKER = "synthetic-sensitive-marker-48291"


def _logger(stream: StringIO, *, level: str = "INFO") -> logging.Logger:
    settings = Settings(_env_file=None, app_env="testing", log_level=level)
    return configure_logging(
        settings,
        stream=stream,
        logger_name=f"govsavi.tests.{uuid4()}",
    )


def _app_with_log_stream(monkeypatch: pytest.MonkeyPatch, stream: StringIO):
    logger = _logger(stream)
    monkeypatch.setattr(
        "app.main.configure_logging",
        lambda _settings, **_kwargs: logger,
    )
    return create_app()


def test_structured_request_log_is_json_and_uses_safe_fields() -> None:
    stream = StringIO()
    logger = _logger(stream)

    log_request_completion(
        logger,
        request_id="3f75bbfd-4961-4d7b-b2ea-a80c5fdd0f78",
        method="GET",
        route_template="/api/v1/services/{service_id}",
        status_code=200,
        duration_ms=1.23456,
    )

    entry = json.loads(stream.getvalue())
    assert entry == {
        "timestamp": entry["timestamp"],
        "level": "INFO",
        "application": "GovSavi",
        "environment": "testing",
        "event": "http_request_completed",
        "request_id": "3f75bbfd-4961-4d7b-b2ea-a80c5fdd0f78",
        "http_method": "GET",
        "route_template": "/api/v1/services/{service_id}",
        "status_code": 200,
        "duration_ms": 1.235,
    }
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", entry["timestamp"])


def test_configured_log_level_filters_request_events() -> None:
    stream = StringIO()
    logger = _logger(stream, level="WARNING")

    log_request_completion(
        logger,
        request_id="3f75bbfd-4961-4d7b-b2ea-a80c5fdd0f78",
        method="GET",
        route_template="/health",
        status_code=200,
        duration_ms=0.1,
    )

    assert logger.level == logging.WARNING
    assert stream.getvalue() == ""


def test_logging_configuration_does_not_add_duplicate_handlers() -> None:
    stream = StringIO()
    settings = Settings(_env_file=None, app_env="testing")
    logger_name = f"govsavi.tests.{uuid4()}"

    first_logger = configure_logging(settings, stream=stream, logger_name=logger_name)
    second_logger = configure_logging(settings, stream=stream, logger_name=logger_name)

    assert first_logger is second_logger
    assert len(first_logger.handlers) == 1


def test_request_context_is_reset_after_asgi_completion() -> None:
    logger = _logger(StringIO())
    observed_request_ids: list[str | None] = []

    async def downstream(scope, receive, send) -> None:
        observed_request_ids.append(current_request_id())
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(_message) -> None:
        return None

    async def run_request() -> None:
        middleware = RequestCorrelationMiddleware(downstream, logger=logger)
        await middleware(
            {
                "type": "http",
                "asgi": {"version": "3.0"},
                "method": "GET",
                "path": "/",
                "headers": [],
                "state": {},
            },
            receive,
            send,
        )
        assert current_request_id() is None

    asyncio.run(run_request())
    assert len(observed_request_ids) == 1
    assert UUID(observed_request_ids[0])


def test_request_context_is_reset_after_unexpected_exception() -> None:
    stream = StringIO()
    logger = _logger(stream)

    async def downstream(_scope, _receive, _send) -> None:
        assert current_request_id() is not None
        raise RuntimeError(SENSITIVE_MARKER)

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    messages = []

    async def send(message) -> None:
        messages.append(message)

    async def run_request() -> None:
        middleware = RequestCorrelationMiddleware(downstream, logger=logger)
        await middleware(
            {
                "type": "http",
                "asgi": {"version": "3.0"},
                "method": "GET",
                "path": "/",
                "headers": [],
                "state": {},
            },
            receive,
            send,
        )
        assert current_request_id() is None

    asyncio.run(run_request())
    assert messages[0]["status"] == 500
    assert SENSITIVE_MARKER not in stream.getvalue()


def test_server_generates_and_returns_request_id_ignoring_client_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    application = _app_with_log_stream(monkeypatch, StringIO())
    client_request_id = SENSITIVE_MARKER

    response = TestClient(application).get(
        "/api/v1/health",
        headers={"X-Request-ID": client_request_id},
    )

    response_request_id = response.headers["x-request-id"]
    assert UUID(response_request_id)
    assert response_request_id != client_request_id
    assert response.json() == {"status": "ok", "service": "GovSavi", "version": "0.1.0"}


def test_error_body_and_header_include_the_same_request_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream = StringIO()
    application = _app_with_log_stream(monkeypatch, stream)

    @application.get("/__test/unexpected")
    def unexpected_error() -> None:
        raise RuntimeError(SENSITIVE_MARKER)

    response = TestClient(application, raise_server_exceptions=False).get("/__test/unexpected")

    assert response.status_code == 500
    assert response.headers["x-request-id"] == response.json()["request_id"]
    assert UUID(response.json()["request_id"])
    assert SENSITIVE_MARKER not in response.text
    assert SENSITIVE_MARKER not in stream.getvalue()
    assert "Traceback" not in stream.getvalue()
    entry = json.loads(stream.getvalue())
    assert entry["status_code"] == 500
    assert entry["route_template"] == "/__test/unexpected"
    assert entry["request_id"] == response.headers["x-request-id"]


def test_handled_error_responses_include_request_correlation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    application = _app_with_log_stream(monkeypatch, StringIO())

    response = TestClient(application).get("/route-with-no-match")

    assert response.status_code == 404
    assert response.headers["x-request-id"] == response.json()["request_id"]
    assert UUID(response.json()["request_id"])


def test_request_ids_are_unique_and_isolated_between_concurrent_requests(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    application = _app_with_log_stream(monkeypatch, StringIO())

    @application.get("/__test/request-context")
    async def request_context() -> dict[str, str | None]:
        await asyncio.sleep(0.01)
        return {"request_id": current_request_id()}

    def request_id_from_response(_index: int) -> tuple[str, str]:
        with TestClient(application) as client:
            response = client.get("/__test/request-context")
        return response.headers["x-request-id"], response.json()["request_id"]

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(request_id_from_response, range(16)))

    header_ids = [header_id for header_id, _ in results]
    assert len(set(header_ids)) == len(header_ids)
    assert all(header_id == body_id for header_id, body_id in results)


def test_logs_use_route_templates_and_never_raw_paths_or_query_strings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream = StringIO()
    application = _app_with_log_stream(monkeypatch, stream)

    @application.get("/__test/citizens/{citizen_id}")
    def citizen_route(citizen_id: str) -> dict[str, bool]:
        return {"ok": bool(citizen_id)}

    response = TestClient(application).get(
        f"/__test/citizens/{SENSITIVE_MARKER}?token={SENSITIVE_MARKER}"
    )

    assert response.status_code == 200
    log_text = stream.getvalue()
    assert SENSITIVE_MARKER not in log_text
    entry = json.loads(log_text)
    assert entry["route_template"] == "/__test/citizens/{citizen_id}"
    assert entry["http_method"] == "GET"


def test_unmatched_route_logging_uses_safe_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream = StringIO()
    application = _app_with_log_stream(monkeypatch, stream)

    response = TestClient(application).get(f"/unmatched/{SENSITIVE_MARKER}?id={SENSITIVE_MARKER}")

    assert response.status_code == 404
    entry = json.loads(stream.getvalue())
    assert entry["route_template"] == "<unmatched>"
    assert SENSITIVE_MARKER not in stream.getvalue()


def test_uvicorn_access_records_are_replaced_by_structured_request_events() -> None:
    stream = StringIO()
    logger = logging.getLogger("uvicorn.access")
    handler = logging.StreamHandler(stream)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    install_uvicorn_access_log_filter()
    try:
        logger.info(
            '%s - "%s %s HTTP/%s" %d',
            SENSITIVE_MARKER,
            "GET",
            f"/private/{SENSITIVE_MARKER}?token={SENSITIVE_MARKER}",
            "1.1",
            200,
        )
    finally:
        logger.removeHandler(handler)

    assert stream.getvalue() == ""
