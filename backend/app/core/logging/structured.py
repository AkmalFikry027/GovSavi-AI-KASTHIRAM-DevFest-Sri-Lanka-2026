"""Structured JSON logging with an explicit operational metadata allowlist."""

import json
import logging
from contextvars import ContextVar, Token
from datetime import UTC, datetime
from enum import StrEnum
from logging import LogRecord, StreamHandler
from math import isfinite
from typing import TextIO
from uuid import UUID

from app.core.config import Settings

_REQUEST_ID: ContextVar[str | None] = ContextVar("govsavi_request_id", default=None)
_HANDLER_MARKER = "_govsavi_json_handler"
_ACCESS_FILTER_MARKER = "_govsavi_access_redaction_filter"
_SAFE_METHODS = frozenset({"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"})
_SAFE_ROUTE_CHARACTERS = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._~/{}/:-"
)


class LogEvent(StrEnum):
    """Stable names for application operational events."""

    HTTP_REQUEST_COMPLETED = "http_request_completed"
    AI_OPERATION_COMPLETED = "ai_operation_completed"


def current_request_id() -> str | None:
    """Return the server-generated request ID in the current async context."""
    return _REQUEST_ID.get()


def bind_request_id(request_id: str) -> Token[str | None]:
    """Set the current request ID and return its context-reset token."""
    return _REQUEST_ID.set(request_id)


def reset_request_id(token: Token[str | None]) -> None:
    """Restore the request context that was active before binding an ID."""
    _REQUEST_ID.reset(token)


class _JSONFormatter(logging.Formatter):
    def __init__(self, application: str, environment: str) -> None:
        super().__init__()
        self._application = application
        self._environment = environment

    def format(self, record: LogRecord) -> str:
        request_id = getattr(record, "_govsavi_request_id", None) or current_request_id()
        try:
            safe_request_id = str(UUID(request_id)) if isinstance(request_id, str) else None
        except ValueError:
            safe_request_id = None

        event = getattr(record, "_govsavi_event", None)
        if event not in {
            LogEvent.HTTP_REQUEST_COMPLETED.value,
            LogEvent.AI_OPERATION_COMPLETED.value,
        }:
            event = "application_event"
        payload: dict[str, str | int | float | None] = {
            "timestamp": datetime.now(UTC)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "level": record.levelname,
            "application": self._application,
            "environment": self._environment,
            "event": event,
            "request_id": safe_request_id,
        }
        for field in ("http_method", "route_template", "status_code", "duration_ms"):
            value = getattr(record, f"_govsavi_{field}", None)
            if field == "http_method":
                payload[field] = (
                    value if isinstance(value, str) and value in _SAFE_METHODS else "OTHER"
                )
            elif field == "route_template":
                payload[field] = _safe_route_template(value)
            elif field == "status_code":
                payload[field] = (
                    value
                    if isinstance(value, int)
                    and not isinstance(value, bool)
                    and 100 <= value <= 599
                    else 500
                )
            elif field == "duration_ms":
                payload[field] = (
                    value
                    if isinstance(value, (int, float))
                    and not isinstance(value, bool)
                    and isfinite(value)
                    and value >= 0
                    else 0.0
                )
        if event == LogEvent.AI_OPERATION_COMPLETED.value:
            outcome = getattr(record, "_govsavi_ai_outcome", None)
            payload["outcome"] = (
                outcome
                if isinstance(outcome, str)
                and outcome
                in {
                    "denied",
                    "invalid_request",
                    "privacy_rejected",
                    "critical_information_unavailable",
                    "insufficient_information",
                    "retrieval_unavailable",
                    "provider_disabled",
                    "provider_unavailable",
                    "invalid_provider_response",
                    "unsupported_critical_claim",
                    "invalid_citations",
                    "synthetic_answer",
                    "grounded_answer",
                }
                else "unknown"
            )
            for output_name, record_name, maximum in (
                ("processing_duration_ms", "_govsavi_ai_duration_ms", 60000),
                ("retrieved_segment_count", "_govsavi_ai_retrieved_segments", 100),
                ("provider_invocation_count", "_govsavi_ai_provider_invocations", 2),
            ):
                value = getattr(record, record_name, None)
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    payload[output_name] = max(0, min(maximum, round(value, 3)))
        return json.dumps(payload, separators=(",", ":"), ensure_ascii=True)


def configure_logging(
    settings: Settings,
    *,
    stream: TextIO | None = None,
    logger_name: str = "govsavi",
) -> logging.Logger:
    """Configure only the named application logger, without changing the root logger."""
    level = logging.getLevelNamesMapping()[settings.log_level]
    logger = logging.getLogger(logger_name)
    logger.setLevel(level)
    logger.propagate = False

    handler = next(
        (candidate for candidate in logger.handlers if getattr(candidate, _HANDLER_MARKER, False)),
        None,
    )
    if handler is None:
        handler = StreamHandler(stream)
        setattr(handler, _HANDLER_MARKER, True)
        logger.addHandler(handler)
    elif stream is not None and isinstance(handler, StreamHandler):
        handler.setStream(stream)

    handler.setLevel(level)
    handler.setFormatter(_JSONFormatter(settings.app_name, settings.app_env))
    install_uvicorn_access_log_filter()
    return logger


def log_request_completion(
    logger: logging.Logger,
    *,
    request_id: str,
    method: str,
    route_template: str,
    status_code: int,
    duration_ms: float,
) -> None:
    """Emit one completion event using only approved request metadata."""
    safe_method = method if method in _SAFE_METHODS else "OTHER"
    safe_status = status_code if 100 <= status_code <= 599 else 500
    safe_duration = max(0.0, round(duration_ms, 3))
    logger.info(
        LogEvent.HTTP_REQUEST_COMPLETED.value,
        extra={
            "_govsavi_event": LogEvent.HTTP_REQUEST_COMPLETED.value,
            "_govsavi_request_id": request_id,
            "_govsavi_http_method": safe_method,
            "_govsavi_route_template": route_template,
            "_govsavi_status_code": safe_status,
            "_govsavi_duration_ms": safe_duration,
        },
    )


def log_ai_operation_completion(
    logger: logging.Logger,
    *,
    outcome: str,
    duration_ms: float,
    retrieved_segment_count: int,
    provider_invocation_count: int,
) -> None:
    """Emit only allowlisted AI operation metadata; never include content or errors."""
    logger.info(
        LogEvent.AI_OPERATION_COMPLETED.value,
        extra={
            "_govsavi_event": LogEvent.AI_OPERATION_COMPLETED.value,
            "_govsavi_ai_outcome": outcome,
            "_govsavi_ai_duration_ms": max(0.0, round(duration_ms, 3)),
            "_govsavi_ai_retrieved_segments": max(0, min(retrieved_segment_count, 100)),
            "_govsavi_ai_provider_invocations": max(0, min(provider_invocation_count, 2)),
        },
    )


class _UvicornAccessLogFilter(logging.Filter):
    """Suppress Uvicorn access records replaced by app-level JSON events."""

    def filter(self, record: LogRecord) -> bool:
        return False


def _safe_route_template(value: object) -> str:
    if (
        isinstance(value, str)
        and value.startswith("/")
        and all(character in _SAFE_ROUTE_CHARACTERS for character in value)
    ):
        return value
    return "<unmatched>"


def install_uvicorn_access_log_filter() -> None:
    """Suppress default Uvicorn access records without replacing its handlers."""
    logger = logging.getLogger("uvicorn.access")
    if not any(getattr(item, _ACCESS_FILTER_MARKER, False) for item in logger.filters):
        access_filter = _UvicornAccessLogFilter()
        setattr(access_filter, _ACCESS_FILTER_MARKER, True)
        logger.addFilter(access_filter)
