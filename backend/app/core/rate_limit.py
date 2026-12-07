"""Per-process demo guard for paid AI calls; deploy behind a shared gateway."""
from collections import deque
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request

from app.core.config import get_settings


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self._calls: dict[str, deque[float]] = {}
        self._lock = Lock()

    def check(self, key: str, limit: int, now: float | None = None) -> None:
        at = monotonic() if now is None else now
        with self._lock:
            calls = self._calls.setdefault(key, deque())
            while calls and calls[0] <= at - 60:
                calls.popleft()
            if len(calls) >= limit:
                raise HTTPException(status_code=429, detail="Too many assistant requests; try again shortly",
                                    headers={"Retry-After": str(max(1, int(60 - (at - calls[0]))))})
            calls.append(at)
            if len(self._calls) > 10000:
                self._calls = {client: recent for client, recent in self._calls.items()
                               if recent and recent[-1] > at - 60}


_limiter = SlidingWindowLimiter()


def enforce_ai_rate_limit(request: Request) -> None:
    client = request.client.host if request.client else "unknown"
    _limiter.check(client, get_settings().ai_rate_limit_per_minute)
