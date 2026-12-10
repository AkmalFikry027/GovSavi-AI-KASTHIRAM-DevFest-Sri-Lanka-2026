"""Server-generated request correlation IDs and privacy-safe lifecycle logging."""

from logging import Logger
from time import perf_counter
from uuid import uuid4

from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.exceptions.handlers import handle_unexpected_exception
from app.core.logging import bind_request_id, log_request_completion, reset_request_id

_REQUEST_ID_HEADER = b"x-request-id"


class RequestCorrelationMiddleware:
    """Attach an untrusted-input-independent request ID to every HTTP exchange."""

    def __init__(self, app: ASGIApp, *, logger: Logger) -> None:
        self.app = app
        self.logger = logger

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = str(uuid4())
        scope.setdefault("state", {})["request_id"] = request_id
        context_token = bind_request_id(request_id)
        started_at = perf_counter()
        status_code = 500
        response_started = False

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code, response_started
            if message["type"] == "http.response.start":
                response_status = message["status"]
                status_code = response_status if isinstance(response_status, int) else 500
                response_started = True
                headers = [
                    (name, value)
                    for name, value in message.get("headers", [])
                    if name.lower() != _REQUEST_ID_HEADER
                ]
                headers.append((_REQUEST_ID_HEADER, request_id.encode("ascii")))
                message["headers"] = headers
            await send(message)

        try:
            try:
                await self.app(scope, receive, send_with_request_id)
            except Exception as exception:
                if response_started:
                    raise
                request = Request(scope, receive=receive)
                response = await handle_unexpected_exception(request, exception)
                await response(scope, receive, send_with_request_id)
        finally:
            duration_ms = (perf_counter() - started_at) * 1000
            try:
                log_request_completion(
                    self.logger,
                    request_id=request_id,
                    method=_safe_method(scope.get("method")),
                    route_template=_route_template(scope),
                    status_code=status_code,
                    duration_ms=duration_ms,
                )
            finally:
                reset_request_id(context_token)


def _safe_method(value: object) -> str:
    if isinstance(value, str) and value in {
        "GET",
        "HEAD",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS",
    }:
        return value
    return "OTHER"


def _route_template(scope: Scope) -> str:
    route_template = getattr(scope.get("route"), "path", None)
    if not isinstance(route_template, str):
        return "<unmatched>"

    application = scope.get("app")
    settings = getattr(getattr(application, "state", None), "settings", None)
    api_prefix = getattr(settings, "api_v1_prefix", None)
    request_path = scope.get("path")
    if (
        isinstance(api_prefix, str)
        and isinstance(request_path, str)
        and (request_path == api_prefix or request_path.startswith(f"{api_prefix}/"))
        and route_template != api_prefix
        and not route_template.startswith(f"{api_prefix}/")
    ):
        return f"{api_prefix.rstrip('/')}/{route_template.lstrip('/')}"
    return route_template
