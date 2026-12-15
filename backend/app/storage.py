"""Private file storage for documents.

LocalStorage keeps files in a folder on the server (development and a single
server). For deployment the same three methods can be backed by cloud object
storage (Cloudflare R2 / S3) without changing the callers: the database only
stores the key.
"""
import re
from pathlib import Path

KEY_PATTERN = re.compile(r"^[a-z0-9_]+(?:/[A-Za-z0-9_-]+)*/[0-9a-f]{32}\.(?:pdf|docx)$")


class StorageError(Exception):
    pass


class LocalStorage:
    def __init__(self, root: str | Path):
        self.root = Path(root)

    def _path(self, key: str) -> Path:
        # Keys are made by the app; refuse anything else so a key can never point outside the folder.
        if not KEY_PATTERN.match(key) or ".." in key:
            raise StorageError("Invalid storage key.")
        return self.root / key

    def put(self, key: str, data: bytes) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".part")
        tmp.write_bytes(data)
        tmp.replace(path)

    def path(self, key: str) -> Path | None:
        """The local file for a key, or None if it is missing."""
        path = self._path(key)
        return path if path.is_file() else None

    def read(self, key: str) -> bytes:
        path = self.path(key)
        if path is None:
            raise StorageError("The file is missing from storage.")
        return path.read_bytes()

    def delete(self, key: str) -> None:
        path = self._path(key)
        path.unlink(missing_ok=True)
