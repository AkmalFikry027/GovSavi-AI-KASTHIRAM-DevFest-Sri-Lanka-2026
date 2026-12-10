"""Bound AI request bodies before multipart or JSON parsing."""

from typing import Any, cast

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import Settings
from app.core.exceptions.codes import ErrorCode
from app.core.exceptions.schemas import APIError, APIErrorResponse


class VoiceBodyLimitMiddleware:
    def __init__(self, app: ASGIApp, settings: Settings) -> None:
        self.app = app
        self.limits = {
            f"{settings.api_v1_prefix}/voice/transcriptions": (
                settings.voice_max_upload_size_mb * 1024 * 1024 + 65536
            ),
            f"{settings.api_v1_prefix}/assistant/answers": 16384,
        }

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        path = scope.get("path")
        limit = (
            self.limits.get(path) if scope.get("type") == "http" and isinstance(path, str) else None
        )
        if limit is None:
            await self.app(scope, receive, send)
            return
        headers = dict(scope.get("headers", []))
        try:
            declared = int(headers.get(b"content-length", b"0"))
        except ValueError:
            declared = 0
        if declared > limit:
            await self._reject(send, scope)
            return
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body.extend(message.get("body", b""))
            if len(body) > limit:
                await self._reject(send, scope)
                return
            if not message.get("more_body", False):
                break
        delivered = False

        async def replay() -> Message:
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return cast(dict[str, Any], await receive())

        await self.app(scope, replay, send)

    @staticmethod
    async def _reject(send: Send, scope: Scope) -> None:
        state = scope.get("state")
        request_id = state.get("request_id") if isinstance(state, dict) else None
        if not isinstance(request_id, str):
            request_id = None
        payload = (
            APIErrorResponse(
                error=APIError(
                    code=ErrorCode.PAYLOAD_TOO_LARGE,
                    message="The request payload is too large.",
                ),
                request_id=request_id,
            )
            .model_dump_json()
            .encode("utf-8")
        )
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(payload)).encode("ascii")),
                ],
            }
        )
        await send({"type": "http.response.body", "body": payload})
