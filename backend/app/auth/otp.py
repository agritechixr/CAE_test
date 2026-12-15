"""One-time passwords for login.

Codes are 6 random digits, stored only as an HMAC, expire after a few
minutes, allow a limited number of wrong entries, and can be re-sent only
after a cooldown (with a cap per 15-minute window).

Pending codes live in this process's memory: a restart cancels them (the user
simply asks for a new one), and with several API instances this must move to
a shared store such as Redis or PostgreSQL.
"""
import hashlib
import hmac
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

WINDOW_SECONDS = 15 * 60


class OtpError(Exception):
    message = "The OTP could not be verified."


class OtpCooldownError(OtpError):
    def __init__(self, retry_after: int):
        super().__init__(retry_after)
        self.retry_after = retry_after
        self.message = f"Please wait {retry_after} seconds before requesting another OTP."


class OtpRateLimitError(OtpCooldownError):
    def __init__(self, retry_after: int):
        super().__init__(retry_after)
        self.message = "Too many OTP requests. Please try again later."


class OtpInvalidError(OtpError):
    def __init__(self, attempts_left: int):
        super().__init__(attempts_left)
        self.attempts_left = attempts_left
        self.message = f"Incorrect OTP. {attempts_left} attempt(s) left."


class OtpExpiredError(OtpError):
    message = "This OTP has expired or was not requested. Please request a new one."


class OtpLockedError(OtpError):
    message = "Too many incorrect attempts. Please request a new OTP."


@dataclass
class _Pending:
    code_hash: str
    channel: str  # "email" or "phone"
    expires_at: float
    attempts_left: int


class OtpService:
    def __init__(
        self,
        secret: str,
        ttl_seconds: int = 300,
        resend_seconds: int = 60,
        max_attempts: int = 5,
        max_sends_per_window: int = 5,
        clock: Callable[[], float] = time.monotonic,
    ):
        self._secret = secret.encode()
        self.ttl = ttl_seconds
        self.resend = resend_seconds
        self.max_attempts = max_attempts
        self.max_sends = max_sends_per_window
        self._clock = clock
        self._pending: dict[str, _Pending] = {}
        self._sends: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def _hash(self, key: str, code: str) -> str:
        return hmac.new(self._secret, f"{key}:{code}".encode(), hashlib.sha256).hexdigest()

    def issue(self, key: str, channel: str) -> str:
        """Create a new code for `key` (the user id), replacing any pending one."""
        now = self._clock()
        with self._lock:
            sends = [t for t in self._sends.get(key, []) if now - t < WINDOW_SECONDS]
            if sends and now - sends[-1] < self.resend:
                raise OtpCooldownError(int(self.resend - (now - sends[-1])) + 1)
            if len(sends) >= self.max_sends:
                raise OtpRateLimitError(int(WINDOW_SECONDS - (now - sends[0])) + 1)
            code = f"{secrets.randbelow(10**6):06d}"
            self._pending[key] = _Pending(self._hash(key, code), channel, now + self.ttl, self.max_attempts)
            self._sends[key] = [*sends, now]
            return code

    def verify(self, key: str, code: str) -> str:
        """Check the code; returns the channel it was sent to. Each code works once."""
        now = self._clock()
        with self._lock:
            pending = self._pending.get(key)
            if pending is None or now > pending.expires_at:
                self._pending.pop(key, None)
                raise OtpExpiredError()
            if not hmac.compare_digest(pending.code_hash, self._hash(key, code.strip())):
                pending.attempts_left -= 1
                if pending.attempts_left <= 0:
                    del self._pending[key]
                    raise OtpLockedError()
                raise OtpInvalidError(pending.attempts_left)
            del self._pending[key]
            return pending.channel
