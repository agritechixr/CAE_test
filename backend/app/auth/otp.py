"""One-time passwords for login.

Codes are 6 random digits, stored only as an HMAC, expire after a few
minutes, allow a limited number of wrong entries, and can be re-sent only
after a cooldown (with a cap per 15-minute window).

Pending codes are kept in a small JSON file guarded by a file lock (next to
users.csv), so every API worker process on the server sees the same codes:
the OTP can be requested on one worker and checked on another. Without a
file (tests) they live in this process's memory.
"""
import fcntl
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path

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
    payload: str = ""


@dataclass(frozen=True)
class OtpResult:
    channel: str
    payload: str  # e.g. the new email address for an email change


class OtpService:
    def __init__(
        self,
        secret: str,
        ttl_seconds: int = 300,
        resend_seconds: int = 60,
        max_attempts: int = 5,
        max_sends_per_window: int = 5,
        clock: Callable[[], float] = time.time,  # wall clock: shared between processes
        state_path: str | Path | None = None,
    ):
        self._secret = secret.encode()
        self.ttl = ttl_seconds
        self.resend = resend_seconds
        self.max_attempts = max_attempts
        self.max_sends = max_sends_per_window
        self._clock = clock
        self._path = Path(state_path) if state_path else None
        self._memory: dict = {"pending": {}, "sends": {}, "last_sent": {}}
        self._lock = threading.Lock()

    @contextmanager
    def _state(self) -> Iterator[dict]:
        """The shared state, locked for the duration (thread lock + file lock across processes)."""
        with self._lock:
            if self._path is None:
                yield self._memory
                return
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._path.with_suffix(".lock"), "a") as lock_file:
                fcntl.flock(lock_file, fcntl.LOCK_EX)
                try:
                    try:
                        state = json.loads(self._path.read_text())
                    except (FileNotFoundError, ValueError):
                        state = {"pending": {}, "sends": {}, "last_sent": {}}
                    try:
                        yield state
                    except OtpError:
                        self._save(state)  # e.g. a wrong code still uses up an attempt
                        raise
                    self._save(state)
                finally:
                    fcntl.flock(lock_file, fcntl.LOCK_UN)

    def _save(self, state: dict) -> None:
        self._prune(state)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state))
        os.chmod(tmp, 0o600)
        os.replace(tmp, self._path)

    def _prune(self, state: dict) -> None:
        now = self._clock()
        state["pending"] = {k: v for k, v in state["pending"].items() if v["expires_at"] > now}
        state["sends"] = {k: [t for t in v if now - t < WINDOW_SECONDS] for k, v in state["sends"].items()}
        state["sends"] = {k: v for k, v in state["sends"].items() if v}
        state["last_sent"] = {k: t for k, t in state["last_sent"].items() if now - t < max(self.resend, 1)}

    def _hash(self, key: str, code: str) -> str:
        return hmac.new(self._secret, f"{key}:{code}".encode(), hashlib.sha256).hexdigest()

    def issue(self, key: str, channel: str, *, rate_key: str | None = None, payload: str = "") -> str:
        """Create a new code for `key` (purpose:user), replacing any pending one.

        The resend cooldown is per `key`, so a login OTP does not block an email
        verification OTP a moment later. The send limit per window is counted per
        `rate_key` (the user), across all purposes.
        """
        now = self._clock()
        rate_key = rate_key or key
        with self._state() as state:
            sends = [t for t in state["sends"].get(rate_key, []) if now - t < WINDOW_SECONDS]
            last = state["last_sent"].get(key)
            if last is not None and now - last < self.resend:
                raise OtpCooldownError(int(self.resend - (now - last)) + 1)
            if len(sends) >= self.max_sends:
                raise OtpRateLimitError(int(WINDOW_SECONDS - (now - sends[0])) + 1)
            code = f"{secrets.randbelow(10**6):06d}"
            state["pending"][key] = asdict(_Pending(self._hash(key, code), channel, now + self.ttl,
                                                    self.max_attempts, payload))
            state["sends"][rate_key] = [*sends, now]
            state["last_sent"][key] = now
            return code

    def count_try(self, key: str, limit: int) -> None:
        """Count one try of something guessable (a password); refuse after `limit` tries in 15 minutes."""
        now = self._clock()
        with self._state() as state:
            tries = [t for t in state["sends"].get(key, []) if now - t < WINDOW_SECONDS]
            if len(tries) >= limit:
                raise OtpRateLimitError(int(WINDOW_SECONDS - (now - tries[0])) + 1)
            state["sends"][key] = [*tries, now]

    def allow_resend(self, key: str) -> None:
        """Skip the wait before the next code for `key` (it goes to a corrected address); the limit per window stays."""
        with self._state() as state:
            state["last_sent"].pop(key, None)

    def cancel(self, key: str) -> None:
        with self._state() as state:
            state["pending"].pop(key, None)

    def verify(self, key: str, code: str) -> OtpResult:
        """Check the code. Each code works once."""
        now = self._clock()
        with self._state() as state:
            raw = state["pending"].get(key)
            if raw is None or now > raw["expires_at"]:
                state["pending"].pop(key, None)
                raise OtpExpiredError()
            pending = _Pending(**raw)
            if not hmac.compare_digest(pending.code_hash, self._hash(key, code.strip())):
                raw["attempts_left"] -= 1
                if raw["attempts_left"] <= 0:
                    del state["pending"][key]
                    raise OtpLockedError()
                raise OtpInvalidError(raw["attempts_left"])
            del state["pending"][key]
            return OtpResult(pending.channel, pending.payload)
