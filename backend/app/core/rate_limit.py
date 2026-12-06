"""Thread-safe, bounded-memory in-memory sliding-window rate limiter for login protection."""

from __future__ import annotations

import math
import threading
import time
from collections import deque

from fastapi import Request


def extract_client_ip(request: Request, *, trust_proxy_headers: bool = False) -> str:
    """Resolve client IP safely without blindly trusting spoofable headers."""
    if trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            first = forwarded.split(",", 1)[0].strip()
            if first:
                return first[:64]
        real_ip = request.headers.get("x-real-ip", "").strip()
        if real_ip:
            return real_ip[:64]
    if request.client and request.client.host:
        return request.client.host[:64]
    return "unknown"


class SlidingWindowLoginLimiter:
    """Per-IP and per-username sliding-window login attempt limiter.

    Note: In-memory state applies per worker process. Multi-replica deployments must
    front login endpoints with shared Redis storage or reverse-proxy rate limiting.
    """

    def __init__(self, max_buckets: int = 10_000) -> None:
        self._lock = threading.Lock()
        self._buckets: dict[str, deque[float]] = {}
        self._max_buckets = max_buckets

    def _prune_bucket(self, key: str, cutoff: float) -> deque[float]:
        dq = self._buckets.get(key)
        if dq is None:
            return deque()
        while dq and dq[0] <= cutoff:
            dq.popleft()
        if not dq:
            self._buckets.pop(key, None)
            return deque()
        return dq

    def _evict_if_full(self, cutoff: float) -> None:
        if len(self._buckets) < self._max_buckets:
            return
        stale_keys = [k for k, dq in self._buckets.items() if not dq or dq[-1] <= cutoff]
        for k in stale_keys:
            self._buckets.pop(k, None)
        while len(self._buckets) >= self._max_buckets:
            oldest_key = next(iter(self._buckets))
            self._buckets.pop(oldest_key, None)

    def check_and_record(
        self,
        *,
        client_ip: str,
        username: str,
        window_seconds: int,
        ip_max_attempts: int,
        username_max_attempts: int,
    ) -> int | None:
        """Check rate limits atomically and record attempt if permitted.

        Returns None when permitted, or Retry-After in seconds (>= 1) when throttled.
        """
        now = time.monotonic()
        cutoff = now - float(max(1, window_seconds))
        norm_ip = (client_ip or "unknown").strip()[:64]
        norm_user = (username or "").strip().lower()[:64] or "__empty__"
        ip_key = f"ip:{norm_ip}"
        user_key = f"user:{norm_user}"

        with self._lock:
            self._evict_if_full(cutoff)
            ip_dq = self._prune_bucket(ip_key, cutoff)
            user_dq = self._prune_bucket(user_key, cutoff)

            retry_waits: list[float] = []
            if ip_max_attempts > 0 and len(ip_dq) >= ip_max_attempts:
                retry_waits.append((ip_dq[0] + window_seconds) - now)
            if username_max_attempts > 0 and len(user_dq) >= username_max_attempts:
                retry_waits.append((user_dq[0] + window_seconds) - now)

            if retry_waits:
                return max(1, math.ceil(max(retry_waits)))

            ip_dq.append(now)
            user_dq.append(now)
            self._buckets[ip_key] = ip_dq
            self._buckets[user_key] = user_dq
            return None

    def reset(self) -> None:
        """Clear all tracked rate-limit buckets."""
        with self._lock:
            self._buckets.clear()


login_rate_limiter = SlidingWindowLoginLimiter()
