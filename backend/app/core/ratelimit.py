"""Per-IP rate limits for the endpoints attackers like: login/OTP, payments, starting tests.

In memory (per worker process): simple, no extra service. With N workers the real limit is
up to N times the number below, which still stops brute force and scripted abuse. OTPs also
have their own per-account limits (app/auth/otp.py).
"""
import re
import threading
import time
from collections import deque

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

# (name, method, path regex, max requests, window seconds)
RULES = [
    ("auth", "POST", re.compile(r"^/api/v1/auth/"), 20, 60),
    ("otp", "POST", re.compile(r"^/api/v1/(auth/otp/request|auth/email/correct|auth/forgot|me/verify)"), 6, 60),
    ("orders", "POST", re.compile(r"^/api/v1/(series/[^/]+/(orders|quote|enroll|upi-claim)|orders/)"), 30, 60),
    ("start", "POST", re.compile(r"^/api/v1/tests/[^/]+/start$"), 20, 60),
    ("report", "POST", re.compile(r"^/api/v1/attempts/[^/]+/questions/[^/]+/report$"), 20, 60),
    ("track", "POST", re.compile(r"^/api/v1/track$"), 120, 60),
    ("contact", "POST", re.compile(r"^/api/v1/contact$"), 5, 600),
    ("push", "POST", re.compile(r"^/api/v1/push/"), 10, 600),
    ("review", "PUT", re.compile(r"^/api/v1/me/review$"), 5, 600),
    ("quiz", "POST", re.compile(r"^/api/v1/daily-quiz/answers$"), 20, 60),
    ("try", "POST", re.compile(r"^/api/v1/try/[A-Za-z0-9_]+/answers$"), 20, 60),
    ("upload", "POST", re.compile(r"^/api/v1/admin/(documents|media|questions-import)"), 30, 60),
]


def client_ip(scope: Scope) -> str:
    """The browser's address. In production only Caddy can reach the API, and it sets
    X-Forwarded-For to the real client address; the Next.js proxy passes it along."""
    for name, value in scope.get("headers", []):
        if name == b"x-forwarded-for":
            return value.decode("latin-1").split(",")[0].strip()[:64]
    client = scope.get("client")
    return client[0] if client else "unknown"


class RateLimiter:
    def __init__(self, app: ASGIApp, enabled: bool = True, clock=time.monotonic):
        self.app = app
        self.enabled = enabled
        self.clock = clock
        self.hits: dict[tuple[str, str], deque[float]] = {}
        self.lock = threading.Lock()
        self.last_sweep = 0.0

    def check(self, key: tuple[str, str], limit: int, window: int) -> int:
        """0 if allowed, else seconds to wait."""
        now = self.clock()
        with self.lock:
            if now - self.last_sweep > 300:  # forget idle clients
                self.hits = {k: q for k, q in self.hits.items() if q and now - q[-1] < 600}
                self.last_sweep = now
            q = self.hits.setdefault(key, deque())
            while q and now - q[0] >= window:
                q.popleft()
            if len(q) >= limit:
                return max(1, int(window - (now - q[0])) + 1)
            q.append(now)
            return 0

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if self.enabled and scope["type"] == "http":
            path, method = scope["path"], scope["method"]
            for name, rule_method, pattern, limit, window in RULES:
                if method == rule_method and pattern.match(path):
                    wait = self.check((name, client_ip(scope)), limit, window)
                    if wait:
                        response = JSONResponse({"detail": "Too many requests. Please wait a moment and try again."},
                                                status_code=429, headers={"Retry-After": str(wait)})
                        await response(scope, receive, send)
                        return
        await self.app(scope, receive, send)


class ConcurrencyLimit:
    """At most `limit` API requests run at once per worker (= its database connections).

    Requests beyond that wait here, on the event loop, until one finishes. Without this a
    burst (everyone pressing Start at 10:00) fills every worker thread with requests that
    wait for a pooled connection, while the requests holding connections need a thread to
    finish: a deadlock until the pool times out (found by the Week 8 load test).
    """

    def __init__(self, app: ASGIApp, limit: int, queue_timeout: float = 60):
        self.app = app
        self.limit = limit
        self.queue_timeout = queue_timeout
        self._sem = None

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            await self.app(scope, receive, send)
            return
        import asyncio
        if self._sem is None:
            self._sem = asyncio.Semaphore(self.limit)
        try:
            await asyncio.wait_for(self._sem.acquire(), self.queue_timeout)
        except TimeoutError:
            response = JSONResponse({"detail": "The server is very busy. Please try again in a moment."},
                                    status_code=503, headers={"Retry-After": "5"})
            await response(scope, receive, send)
            return
        try:
            await self.app(scope, receive, send)
        finally:
            self._sem.release()


SECURITY_HEADERS = [
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"strict-origin-when-cross-origin"),
]


class SecurityHeaders:
    """Safe defaults on every API response (JSON is never meant to be framed or sniffed)."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def with_headers(message):
            if message["type"] == "http.response.start":
                present = {k.lower() for k, _ in message.get("headers", [])}
                extra = [(k, v) for k, v in SECURITY_HEADERS if k not in present]
                if scope["path"].startswith("/api/") and b"cache-control" not in present:
                    extra.append((b"cache-control", b"no-store"))
                message["headers"] = list(message.get("headers", [])) + extra
            await send(message)

        await self.app(scope, receive, with_headers)
