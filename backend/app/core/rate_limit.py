"""Small in-process rate limiter for prediction requests."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from threading import Lock
from time import monotonic


@dataclass(frozen=True, slots=True)
class RateLimitDecision:
    allowed: bool
    retry_after_seconds: int
    remaining: int


class SlidingWindowRateLimiter:
    def __init__(self, *, limit: int, window_seconds: int) -> None:
        self._limit = limit
        self._window_seconds = window_seconds
        self._events: defaultdict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str) -> RateLimitDecision:
        if self._limit <= 0:
            return RateLimitDecision(allowed=True, retry_after_seconds=0, remaining=0)

        now = monotonic()
        with self._lock:
            window = self._events[key]
            threshold = now - self._window_seconds
            while window and window[0] <= threshold:
                window.popleft()

            if len(window) >= self._limit:
                retry_after = max(1, int(self._window_seconds - (now - window[0])))
                return RateLimitDecision(
                    allowed=False,
                    retry_after_seconds=retry_after,
                    remaining=0,
                )

            window.append(now)
            remaining = max(self._limit - len(window), 0)

            if not window:
                self._events.pop(key, None)

            return RateLimitDecision(
                allowed=True,
                retry_after_seconds=0,
                remaining=remaining,
            )
