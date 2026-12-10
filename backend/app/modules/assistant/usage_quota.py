"""Bound assistant requests and potential Gemini spend across backend instances."""

import asyncio
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from threading import Lock
from time import time

from app.core.config import Settings
from app.core.exceptions import RateLimitExceededError, ServiceUnavailableError
from app.db.firestore import FirestoreClientProvider


class AssistantUsageQuota:
    """Charge each request before retrieval or generation, including failed requests."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._lock = Lock()
        self._memory: dict[str, int] = {}

    async def consume(self, provider: FirestoreClientProvider, subject: str) -> None:
        if self.settings.ai_rate_limit_backend == "firestore":
            await asyncio.to_thread(self._consume_firestore, provider, subject)
        else:
            self._consume_memory(subject)

    def _limits(self, subject: str, now: float) -> list[tuple[str, int, int]]:
        minute = int(now // 60)
        day = int(now // 86400)
        subject_hash = sha256(subject.encode("utf-8")).hexdigest()
        return [
            (f"minute_subject_{minute}_{subject_hash}", self.settings.ai_requests_per_minute, 60),
            (f"minute_global_{minute}", self.settings.ai_global_requests_per_minute, 60),
            (f"day_global_{day}", self.settings.ai_daily_request_budget, 86400),
        ]

    def _consume_memory(self, subject: str) -> None:
        now = time()
        limits = self._limits(subject, now)
        with self._lock:
            if len(self._memory) > 10000:
                current_minute = int(now // 60)
                current_day = int(now // 86400)
                self._memory = {
                    key: count
                    for key, count in self._memory.items()
                    if key.startswith(
                        (f"minute_subject_{current_minute}_", f"minute_global_{current_minute}")
                    )
                    or key == f"day_global_{current_day}"
                }
            for key, maximum, retry in limits:
                if self._memory.get(key, 0) >= maximum:
                    raise RateLimitExceededError(retry_after_seconds=retry)
            for key, _, _ in limits:
                self._memory[key] = self._memory.get(key, 0) + 1

    def _consume_firestore(self, provider: FirestoreClientProvider, subject: str) -> None:
        try:
            from google.cloud import firestore

            now = time()
            client = provider.get_client()
            limits = self._limits(subject, now)
            documents = [
                client.collection("assistant_usage_quota").document(key) for key, _, _ in limits
            ]
            transaction = client.transaction()

            @firestore.transactional
            def update(tx):  # type: ignore[no-untyped-def]
                snapshots = [document.get(transaction=tx) for document in documents]
                counts = [
                    int((snapshot.to_dict() or {}).get("count", 0)) if snapshot.exists else 0
                    for snapshot in snapshots
                ]
                for count, (_, maximum, retry) in zip(counts, limits, strict=True):
                    if count >= maximum:
                        raise RateLimitExceededError(retry_after_seconds=retry)
                for document, count, (_, _, lifetime) in zip(
                    documents, counts, limits, strict=True
                ):
                    tx.set(
                        document,
                        {
                            "count": count + 1,
                            "expires_at": datetime.now(UTC) + timedelta(seconds=lifetime + 3600),
                        },
                    )

            update(transaction)
        except RateLimitExceededError:
            raise
        except Exception:
            raise ServiceUnavailableError() from None
