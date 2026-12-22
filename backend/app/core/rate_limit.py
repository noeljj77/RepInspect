"""A small in-memory limiter for attempts, such as wrong passwords or new accounts.

State lives in this process only. That is enough for the single-process deployment
this app is built for; running several workers would multiply the allowance, and
a shared store such as Redis would be the next step.
"""

import threading
import time
from collections import deque

from fastapi import Request

from app.core.config import Settings

# Keys are emails and IP addresses chosen by the caller, so the table is capped.
MAX_KEYS = 10_000


class AttemptLimiter:
    def __init__(self, *, max_attempts: int, window_seconds: float) -> None:
        self.max_attempts = max_attempts
        self.window = window_seconds
        self._attempts: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def retry_after(self, key: str) -> int:
        """Seconds until another attempt is allowed, or 0 when one is allowed now."""
        with self._lock:
            attempts = self._recent(key, time.monotonic())
            if len(attempts) < self.max_attempts:
                return 0
            return max(1, int(attempts[0] + self.window - time.monotonic()) + 1)

    def record(self, key: str) -> None:
        with self._lock:
            now = time.monotonic()
            if key not in self._attempts and len(self._attempts) >= MAX_KEYS:
                self._drop_expired(now)
                if len(self._attempts) >= MAX_KEYS:
                    return  # under a flood of distinct keys, keep what we have
            self._attempts.setdefault(key, deque()).append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)

    def _recent(self, key: str, now: float) -> deque[float]:
        attempts = self._attempts.get(key)
        if attempts is None:
            return deque()
        while attempts and attempts[0] <= now - self.window:
            attempts.popleft()
        if not attempts:
            del self._attempts[key]
        return attempts

    def _drop_expired(self, now: float) -> None:
        for key in list(self._attempts):
            self._recent(key, now)


class AuthLimits:
    """The limiters that logins and registrations pass through."""

    def __init__(self, settings: Settings) -> None:
        window = settings.login_window_seconds
        self.login_by_email = AttemptLimiter(
            max_attempts=settings.login_max_failures_per_email, window_seconds=window
        )
        self.login_by_ip = AttemptLimiter(
            max_attempts=settings.login_max_failures_per_ip, window_seconds=window
        )
        self.register_by_ip = AttemptLimiter(
            max_attempts=settings.register_max_attempts_per_ip,
            window_seconds=settings.register_window_seconds,
        )


def client_ip(request: Request, *, trust_proxy_headers: bool) -> str:
    if trust_proxy_headers:
        # The last entry is the one the nearest proxy added; earlier ones can be forged.
        forwarded = request.headers.get("x-forwarded-for", "").split(",")[-1].strip()
        if forwarded:
            return forwarded
    return request.client.host if request.client else "unknown"
