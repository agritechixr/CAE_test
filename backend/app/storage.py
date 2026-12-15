"""Private file storage for documents.

Two backends, chosen with DOCUMENTS_STORAGE:
  * "local"  (default): a folder on the server (DOCUMENTS_DIR).
  * "gdrive": a Google Drive folder (GDRIVE_FOLDER_ID), using the Drive REST API with
    the OAuth token written by `python -m app.gdrive_auth` (see docs/google-drive-storage.md).

The database stores only the key. Keys of files in Drive start with "gdrive/", so files
uploaded before a switch keep working: reads and deletes go to wherever the file is.
Later (Week 8) an R2/S3 class with the same methods can be added the same way.
"""
import json
import re
import time
from pathlib import Path

import httpx

KEY_PATTERN = re.compile(r"^[a-z0-9_]+(?:/[A-Za-z0-9_-]+)*/[0-9a-f]{32}\.(?:pdf|docx)$")
DRIVE_PREFIX = "gdrive/"
DRIVE_ID = re.compile(r"^[A-Za-z0-9_-]{10,200}$")
TOKEN_URL = "https://oauth2.googleapis.com/token"
DRIVE_API = "https://www.googleapis.com/drive/v3"
UPLOAD_API = "https://www.googleapis.com/upload/drive/v3"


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

    def put(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".part")
        tmp.write_bytes(data)
        tmp.replace(path)
        return key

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
        self._path(key).unlink(missing_ok=True)


class GoogleDriveStorage:
    """Files in one Google Drive folder. The token file holds the OAuth client and refresh token."""

    def __init__(self, folder_id: str, token_file: str | Path, client: httpx.Client | None = None):
        if not folder_id or not DRIVE_ID.match(folder_id):
            raise StorageError("GDRIVE_FOLDER_ID is not set to a Google Drive folder id.")
        self.folder_id = folder_id
        self.token_file = Path(token_file)
        self.http = client or httpx.Client(timeout=httpx.Timeout(120, connect=15))
        self._access: tuple[str, float] | None = None

    # ---- auth ----
    def _credentials(self) -> dict:
        try:
            creds = json.loads(self.token_file.read_text())
        except (OSError, ValueError) as exc:
            raise StorageError("Google Drive is not connected: run `python -m app.gdrive_auth` first.") from exc
        if not all(creds.get(k) for k in ("client_id", "client_secret", "refresh_token")):
            raise StorageError("The Google Drive token file is incomplete: run `python -m app.gdrive_auth` again.")
        return creds

    def _token(self) -> str:
        if self._access and self._access[1] > time.time() + 60:
            return self._access[0]
        creds = self._credentials()
        r = self.http.post(TOKEN_URL, data={
            "grant_type": "refresh_token", "refresh_token": creds["refresh_token"],
            "client_id": creds["client_id"], "client_secret": creds["client_secret"]})
        if r.status_code != 200:
            raise StorageError("Google Drive refused the saved login (expired or revoked): "
                               "run `python -m app.gdrive_auth` again.")
        body = r.json()
        self._access = (body["access_token"], time.time() + int(body.get("expires_in", 3600)))
        return self._access[0]

    def _headers(self) -> dict:
        return {"authorization": f"Bearer {self._token()}"}

    @staticmethod
    def _file_id(key: str) -> str:
        file_id = key.removeprefix(DRIVE_PREFIX)
        if not key.startswith(DRIVE_PREFIX) or not DRIVE_ID.match(file_id):
            raise StorageError("Invalid storage key.")
        return file_id

    def _check(self, r: httpx.Response, action: str) -> httpx.Response:
        if r.status_code == 404:
            raise StorageError("The file is missing from Google Drive (deleted, or the folder is not shared "
                               "with the connected account).")
        if r.status_code >= 400:
            raise StorageError(f"Google Drive could not {action} the file (HTTP {r.status_code}).")
        return r

    # ---- files ----
    def put(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        """Upload (resumable, so large PDFs work) and return the new key: gdrive/<file id>."""
        name = key.replace("/", "__")  # readable in Drive: kind__exam__year__random.pdf
        start = self._check(self.http.post(
            f"{UPLOAD_API}/files", params={"uploadType": "resumable", "supportsAllDrives": "true"},
            headers={**self._headers(), "x-upload-content-type": content_type,
                     "content-type": "application/json; charset=UTF-8"},
            json={"name": name, "parents": [self.folder_id], "mimeType": content_type}), "upload")
        location = start.headers.get("location")
        if not location:
            raise StorageError("Google Drive did not accept the upload.")
        done = self._check(self.http.put(location, content=data, headers={"content-type": content_type}), "upload")
        return DRIVE_PREFIX + done.json()["id"]

    def path(self, key: str) -> None:
        return None  # not on this server's disk

    def read(self, key: str) -> bytes:
        r = self.http.get(f"{DRIVE_API}/files/{self._file_id(key)}",
                          params={"alt": "media", "supportsAllDrives": "true"}, headers=self._headers())
        return self._check(r, "download").content

    def delete(self, key: str) -> None:
        r = self.http.delete(f"{DRIVE_API}/files/{self._file_id(key)}",
                             params={"supportsAllDrives": "true"}, headers=self._headers())
        if r.status_code != 404:  # already gone is fine
            self._check(r, "delete")


class DocumentStorage:
    """New files go to the chosen backend; existing files are read from wherever their key says."""

    def __init__(self, local: LocalStorage, drive: GoogleDriveStorage | None, use_drive: bool):
        self.local = local
        self.drive = drive
        self.use_drive = use_drive

    @property
    def name(self) -> str:
        return "Google Drive" if self.use_drive else "the server"

    def _for(self, key: str):
        if key.startswith(DRIVE_PREFIX):
            if self.drive is None:
                raise StorageError("This file is in Google Drive, but Google Drive is not configured.")
            return self.drive
        return self.local

    def put(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        return (self.drive if self.use_drive else self.local).put(key, data, content_type)

    def path(self, key: str) -> Path | None:
        return self._for(key).path(key)

    def read(self, key: str) -> bytes:
        return self._for(key).read(key)

    def delete(self, key: str) -> None:
        self._for(key).delete(key)


_drive_cache: dict[tuple[str, str], GoogleDriveStorage] = {}


def from_settings(settings) -> DocumentStorage:
    use_drive = settings.documents_storage == "gdrive"
    drive = None
    if settings.gdrive_folder_id:
        cache_key = (settings.gdrive_folder_id, settings.gdrive_token_file)
        if cache_key not in _drive_cache:  # keeps the access token between requests
            _drive_cache[cache_key] = GoogleDriveStorage(settings.gdrive_folder_id, settings.gdrive_token_file)
        drive = _drive_cache[cache_key]
    elif use_drive:
        raise StorageError("DOCUMENTS_STORAGE=gdrive needs GDRIVE_FOLDER_ID.")
    return DocumentStorage(LocalStorage(settings.documents_dir), drive, use_drive)
