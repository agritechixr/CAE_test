"""Append-only audit log of account and admin actions, kept next to users.csv."""
import csv
import fcntl
import json
import threading
from pathlib import Path

from app.auth.csv_store import now_iso

FIELDS = ["at", "actor_id", "action", "target_id", "details"]


class CsvAuditLog:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._lock = threading.Lock()

    def record(self, actor_id: str, action: str, target_id: str, details: dict | None = None) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock, open(self.path, "a", newline="", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                new_file = f.tell() == 0
                writer = csv.DictWriter(f, fieldnames=FIELDS)
                if new_file:
                    writer.writeheader()
                writer.writerow({
                    "at": now_iso(), "actor_id": actor_id, "action": action, "target_id": target_id,
                    "details": json.dumps(details or {}, ensure_ascii=False, sort_keys=True),
                })
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    def entries(self) -> list[dict[str, str]]:
        if not self.path.exists():
            return []
        with open(self.path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
