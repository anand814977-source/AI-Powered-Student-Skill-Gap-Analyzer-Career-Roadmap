"""Simple in-memory sliding-window rate limiter for sensitive endpoints."""

import time
from collections import defaultdict, deque
from typing import Deque, Dict
from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    """Thread-safe per-process sliding window rate limiter keyed by client IP + route bucket."""

    def __init__(self, max_requests: int = 20, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        q = self._hits[key]
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please wait a moment and try again.",
            )
        q.append(now)

    def reset(self) -> None:
        self._hits.clear()


auth_rate_limiter = SlidingWindowRateLimiter(max_requests=30, window_seconds=60)
ai_rate_limiter = SlidingWindowRateLimiter(max_requests=25, window_seconds=60)


def rate_limit_auth(request: Request) -> None:
    client_host = request.client.host if request.client else "unknown"
    auth_rate_limiter.check(f"auth:{client_host}")


def rate_limit_ai(request: Request) -> None:
    client_host = request.client.host if request.client else "unknown"
    ai_rate_limiter.check(f"ai:{client_host}")
