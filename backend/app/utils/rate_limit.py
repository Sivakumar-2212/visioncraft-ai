import time
from collections import defaultdict, deque
from threading import Lock
from fastapi import HTTPException, Request, status


class InMemoryRateLimiter:
    """Sliding-window per-client rate limiter."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, max_requests: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._hits[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Rate limit exceeded ({max_requests} requests per {window_seconds}s). Please wait.",
                )
            q.append(now)


rate_limiter = InMemoryRateLimiter()


def rate_limit(scope: str, max_requests: int = 30, window_seconds: int = 60):
    async def dependency(request: Request) -> None:
        client_ip = request.client.host if request.client else "unknown"
        rate_limiter.check(f"{scope}:{client_ip}", max_requests, window_seconds)

    return dependency
