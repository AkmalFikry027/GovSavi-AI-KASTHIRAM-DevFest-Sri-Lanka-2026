"""Shared endpoint rate limiting with process-local and Firestore backends."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from threading import RLock
from time import time
from typing import Any, Literal

from app.core.config import Settings
from app.core.exceptions import RateLimitExceededError, ServiceUnavailableError
from app.db.firestore import FirestoreClientProvider

API_RATE_LIMIT_COLLECTION = "api_rate_limits"


@dataclass(frozen=True, slots=True)
class RateLimitPolicy:
    """One of the configured public, write, or sensitive-operation limit tiers."""

    category: str
    requests_per_window: int
    burst_requests: int


class ApiRateLimiter:
    """Apply category and burst limits keyed to a verified UID or socket IP."""

    def __init__(self, settings: Settings, provider: FirestoreClientProvider) -> None:
        self._settings = settings
        self._provider = provider
        self._lock = RLock()
        self._memory: dict[str, tuple[int, float]] = {}

    def policy(
        self, category: str, tier: Literal["public", "write", "sensitive"]
    ) -> RateLimitPolicy:
        if tier == "public":
            return RateLimitPolicy(
                category,
                self._settings.api_rate_limit_public_requests,
                self._settings.api_rate_limit_public_burst,
            )
        if tier == "write":
            return RateLimitPolicy(
                category,
                self._settings.api_rate_limit_write_requests,
                self._settings.api_rate_limit_write_burst,
            )
        return RateLimitPolicy(
            category,
            self._settings.api_rate_limit_sensitive_requests,
            self._settings.api_rate_limit_sensitive_burst,
        )

    async def consume(self, subject: str, policy: RateLimitPolicy) -> None:
        subject_hash = sha256(subject.encode("utf-8")).hexdigest()
        if self._settings.api_rate_limit_backend == "firestore":
            await asyncio.to_thread(self._consume_firestore, subject_hash, policy)
            return
        self._consume_memory(subject_hash, policy)

    def _buckets(
        self, subject_hash: str, policy: RateLimitPolicy, now: float
    ) -> tuple[tuple[str, int, int], ...]:
        minute_window = self._settings.api_rate_limit_window_seconds
        burst_window = self._settings.api_rate_limit_burst_window_seconds
        return (
            (
                f"{policy.category}:window:{int(now // minute_window)}:{subject_hash}",
                policy.requests_per_window,
                minute_window,
            ),
            (
                f"{policy.category}:burst:{int(now // burst_window)}:{subject_hash}",
                policy.burst_requests,
                burst_window,
            ),
        )

    def _consume_memory(self, subject_hash: str, policy: RateLimitPolicy) -> None:
        now = time()
        buckets = self._buckets(subject_hash, policy, now)
        with self._lock:
            required_new_keys = sum(key not in self._memory for key, _max, _life in buckets)
            if (
                len(self._memory) + required_new_keys
                > self._settings.api_rate_limit_max_memory_keys
            ):
                self._memory = {key: entry for key, entry in self._memory.items() if entry[1] > now}
                required_new_keys = sum(key not in self._memory for key, _max, _life in buckets)
                if (
                    len(self._memory) + required_new_keys
                    > self._settings.api_rate_limit_max_memory_keys
                ):
                    raise ServiceUnavailableError()
            for key, maximum, _lifetime in buckets:
                count, _expires_at = self._memory.get(key, (0, now))
                if count >= maximum:
                    raise RateLimitExceededError(retry_after_seconds=self._retry_after(now, key))
            for key, _maximum, lifetime in buckets:
                count, _expires_at = self._memory.get(key, (0, now))
                self._memory[key] = (count + 1, now + lifetime)

    def _consume_firestore(self, subject_hash: str, policy: RateLimitPolicy) -> None:
        try:
            from google.cloud import firestore

            now = time()
            buckets = self._buckets(subject_hash, policy, now)
            client = self._provider.get_client()
            documents = [
                client.collection(API_RATE_LIMIT_COLLECTION).document(
                    sha256(key.encode("utf-8")).hexdigest()
                )
                for key, _maximum, _window in buckets
            ]
            transaction = client.transaction()

            @firestore.transactional
            def update(tx: Any) -> None:
                snapshots = [document.get(transaction=tx) for document in documents]
                counts = [
                    int((snapshot.to_dict() or {}).get("count", 0)) if snapshot.exists else 0
                    for snapshot in snapshots
                ]
                for count, (_key, maximum, window) in zip(counts, buckets, strict=True):
                    if count >= maximum:
                        raise RateLimitExceededError(retry_after_seconds=window)
                now_utc = datetime.now(UTC)
                for document, count, (_key, _maximum, window) in zip(
                    documents, counts, buckets, strict=True
                ):
                    tx.set(
                        document,
                        {
                            "count": count + 1,
                            "expires_at": now_utc + timedelta(seconds=window + 3600),
                        },
                    )

            update(transaction)
        except RateLimitExceededError:
            raise
        except Exception:
            raise ServiceUnavailableError() from None

    def _retry_after(self, now: float, key: str) -> int:
        try:
            segments = key.split(":")
            window_id = int(segments[-2])
            window_seconds = (
                self._settings.api_rate_limit_burst_window_seconds
                if segments[-3] == "burst"
                else self._settings.api_rate_limit_window_seconds
            )
        except (ValueError, IndexError):
            return 1
        return max(1, int((window_id + 1) * window_seconds - now))
