# ===== Yeh file kya karti hai =====
# Rate limiter: ek user/IP ek minute me kitni requests kar sakta hai, uski limit.
# Note: memory me hai, isliye sirf ek server process ke liye sahi hai.

"""Simple in-memory sliding-window rate limiter.

Note: per-process only. Multiple workers ke liye Redis chahiye hoga (documented).
"""

import threading
import time
from collections import defaultdict, deque

from fastapi import Request

from app.core.errors import AppError


# Har key (jaise IP) ke liye requests ke time yaad rakhta hai.
class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self.enabled = True

    # Limit cross hui to 429 error, warna request ko count kar lo.
    def check(self, key: str, limit: int, window_seconds: float = 60.0) -> None:
        if not self.enabled:
            return
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] > window_seconds:
                hits.popleft()
            if len(hits) >= limit:
                retry = int(window_seconds - (now - hits[0])) + 1
                raise AppError(429, "rate_limited", f"Too many requests. Try again in {retry}s.")
            hits.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


# Poore app me yahi ek limiter use hota hai.
limiter = RateLimiter()


# IP address se key banata hai, jaise 'auth:127.0.0.1'.
def client_key(request: Request, bucket: str) -> str:
    host = request.client.host if request.client else "unknown"
    return f"{bucket}:{host}"
