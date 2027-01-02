"""User accounts stored in a single CSV file.

Writes are serialised with a process lock plus an OS file lock and replace the
file atomically (write to a temp file, then rename), so a crash mid-write never
leaves a half-written CSV. Suitable for one server and thousands of users; move
to the PostgreSQL `users` table before running several API instances.

The file holds password *hashes* only, never passwords. Keep it out of git.
Uses fcntl, so it runs on Linux/macOS (and in Docker), not on native Windows.
"""
import csv
import fcntl
import os
import threading
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, fields, replace
from datetime import UTC, datetime
from pathlib import Path


@dataclass(frozen=True)
class UserRecord:
    id: str
    name: str
    email: str
    phone: str
    password_hash: str
    role: str = "student"
    is_active: bool = True
    email_verified_at: str = ""
    phone_verified_at: str = ""
    created_at: str = ""
    last_login_at: str = ""
    # Examinations the student prepares for, e.g. "GATE_AG;CWC_MT_TECH", and the main one.
    exam_codes: str = ""
    primary_exam: str = ""
    # The paper page the student chose as theirs ("/exams/ICAR_T3_T4/mains-paper-ii") and its name, shown as "Your paper".
    home_path: str = ""
    home_label: str = ""
    # Bumped on password change/reset or deactivation: older login cookies stop working.
    session_version: int = 0
    # Chosen (optionally) at signup: GATE, ICAR, STATE_PCS, PSU or OTHER. Empty: not said.
    preparing: str = ""

    @property
    def never_confirmed(self) -> bool:
        """Signed up, but never entered a code: nobody has used this account yet."""
        return not (self.email_verified_at or self.phone_verified_at or self.last_login_at)

    @property
    def exam_code_list(self) -> list[str]:
        return [c for c in self.exam_codes.split(";") if c]


FIELDNAMES = [f.name for f in fields(UserRecord)]


class DuplicateUserError(Exception):
    def __init__(self, field: str):
        super().__init__(field)
        self.field = field


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _from_row(row: dict[str, str]) -> UserRecord:
    data = {name: row.get(name, "") or "" for name in FIELDNAMES}
    data["is_active"] = data["is_active"].lower() != "false"
    data["session_version"] = int(data["session_version"] or 0)
    return UserRecord(**data)


def _to_row(user: UserRecord) -> dict[str, str]:
    row = asdict(user)
    row["is_active"] = "true" if user.is_active else "false"
    return row


class CsvUserStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._lock = threading.Lock()
        # Parsed file, reused until the file changes (every write replaces it: new inode).
        self._cache_key: tuple | None = None
        self._cache: list[UserRecord] = []
        self._by_id: dict[str, UserRecord] = {}

    @contextmanager
    def _write_lock(self) -> Iterator[None]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock, open(self.path.with_suffix(".lock"), "a") as lock_file:
            fcntl.flock(lock_file, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock_file, fcntl.LOCK_UN)

    def _read(self, fresh: bool = False) -> list[UserRecord]:
        """All users (a new list each time; the records are immutable)."""
        try:
            st = os.stat(self.path)
        except FileNotFoundError:
            return []
        key = (st.st_ino, st.st_mtime_ns, st.st_size)
        if fresh or key != self._cache_key:
            with open(self.path, newline="", encoding="utf-8") as f:
                users = [_from_row(row) for row in csv.DictReader(f)]
            self._cache, self._by_id, self._cache_key = users, {u.id: u for u in users}, key
        return list(self._cache)

    def _write(self, users: list[UserRecord]) -> None:
        tmp = self.path.with_suffix(".tmp")
        with open(tmp, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writeheader()
            writer.writerows(_to_row(u) for u in users)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, self.path)

    # --- queries ---
    def all(self) -> list[UserRecord]:
        return self._read()

    def get(self, user_id: str) -> UserRecord | None:
        self._read()  # refresh the cache if the file changed
        return self._by_id.get(user_id)

    def find(self, *, email: str | None = None, phone: str | None = None) -> UserRecord | None:
        for u in self._read():
            if (email and u.email == email) or (phone and u.phone == phone):
                return u
        return None

    # --- commands ---
    def create(self, *, name: str, email: str, phone: str, password_hash: str, preparing: str = "") -> UserRecord:
        with self._write_lock():
            users = self._read(fresh=True)
            if any(u.email == email for u in users):
                raise DuplicateUserError("email")
            if any(u.phone == phone for u in users):
                raise DuplicateUserError("phone")
            user = UserRecord(
                id=str(uuid.uuid4()), name=name, email=email, phone=phone,
                password_hash=password_hash, created_at=now_iso(), preparing=preparing,
            )
            self._write([*users, user])
            return user

    def change_contact(self, user_id: str, kind: str, value: str, verified_at: str) -> UserRecord:
        """Set a new email or phone (already verified by OTP), keeping it unique."""
        with self._write_lock():
            users = self._read(fresh=True)
            if any(getattr(u, kind) == value and u.id != user_id for u in users):
                raise DuplicateUserError(kind)
            for i, u in enumerate(users):
                if u.id == user_id:
                    users[i] = replace(u, **{kind: value, f"{kind}_verified_at": verified_at})
                    self._write(users)
                    return users[i]
        raise KeyError(user_id)

    def correct_email(self, user_id: str, email: str) -> UserRecord | None:
        """Replace a mistyped email that was never confirmed. None if the account was confirmed meanwhile."""
        with self._write_lock():
            users = self._read(fresh=True)
            if any(u.email == email and u.id != user_id for u in users):
                raise DuplicateUserError("email")
            for i, u in enumerate(users):
                if u.id == user_id:
                    if not u.never_confirmed:
                        return None
                    users[i] = replace(u, email=email)
                    self._write(users)
                    return users[i]
        raise KeyError(user_id)

    def update(self, user_id: str, **changes: object) -> UserRecord:
        with self._write_lock():
            users = self._read(fresh=True)
            for i, u in enumerate(users):
                if u.id == user_id:
                    users[i] = replace(u, **changes)
                    self._write(users)
                    return users[i]
        raise KeyError(user_id)
