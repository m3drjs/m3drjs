"""Lightweight in-memory sliding-window rate limiter.

Sufficient for a single-process app and for tests. In a multi-instance
deployment this would be replaced by a shared store (e.g. Redis), but the
interface stays the same.
"""
from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

from app.config import settings


class RateLimiter:
    def __init__(self, max_requests: int, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.time()
        dq = self._hits[key]
        while dq and dq[0] <= now - self.window:
            dq.popleft()
        if len(dq) >= self.max_requests:
            retry = int(self.window - (now - dq[0])) + 1
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Try again in {retry}s.",
                headers={"Retry-After": str(retry)},
            )
        dq.append(now)

    def reset(self) -> None:
        self._hits.clear()


default_limiter = RateLimiter(max_requests=settings.RATE_LIMIT_PER_MINUTE, window_seconds=60)


async def rate_limit_dependency(request: Request) -> None:
    """FastAPI dependency — limits by client IP."""
    client = request.client.host if request.client else "unknown"
    # Include the path so different endpoints are not globally coupled.
    key = f"{client}:{request.url.path}"
    default_limiter.check(key)
