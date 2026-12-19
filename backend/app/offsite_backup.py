"""Copy encrypted backup files off this machine, into a "site-backups" folder inside the Google Drive folder.

    python -m app.offsite_backup FILE [FILE ...]     upload, then remove copies older than KEEP_DAYS
    python -m app.offsite_backup --list              list the copies in Drive
    python -m app.offsite_backup --download NAME OUT download one copy

Files must already be encrypted (deploy/backup scripts use `openssl enc -aes-256-cbc -pbkdf2`). Only files
whose names start with "agriengg-backup-" are ever deleted, and only inside the site-backups folder.
"""
import sys
import time

import httpx
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.core.config import get_settings
from app.storage import DRIVE_API, GoogleDriveStorage, StorageError

FOLDER_NAME = "site-backups"
PREFIX = "agriengg-backup-"
KEEP_DAYS = 14
FOLDER_MIME = "application/vnd.google-apps.folder"
RETRIES = 7  # about 30 minutes in all: rides out a Wi-Fi drop or a router restart at night
WAIT_SECONDS = 300


def _drive() -> GoogleDriveStorage:
    s = get_settings()
    return GoogleDriveStorage(s.gdrive_folder_id, s.gdrive_token_file)


def _list(drive: GoogleDriveStorage, query: str) -> list[dict]:
    files, page = [], None
    while True:
        params = {"q": query, "fields": "nextPageToken, files(id, name, size, createdTime)", "pageSize": 200,
                  "supportsAllDrives": "true", "includeItemsFromAllDrives": "true"}
        if page:
            params["pageToken"] = page
        body = drive._check(drive.http.get(f"{DRIVE_API}/files", params=params, headers=drive._headers()), "list").json()
        files += body.get("files", [])
        page = body.get("nextPageToken")
        if not page:
            return files


def _folder(drive: GoogleDriveStorage) -> str:
    found = _list(drive, f"name = '{FOLDER_NAME}' and mimeType = '{FOLDER_MIME}' "
                         f"and '{drive.folder_id}' in parents and trashed = false")
    if found:
        return found[0]["id"]
    r = drive.http.post(f"{DRIVE_API}/files", params={"supportsAllDrives": "true"}, headers=drive._headers(),
                        json={"name": FOLDER_NAME, "mimeType": FOLDER_MIME, "parents": [drive.folder_id]})
    return drive._check(r, "create the backup folder for").json()["id"]


def _retry(action):
    for attempt in range(RETRIES):
        try:
            return action()
        except (StorageError, httpx.HTTPError) as exc:  # Google refused, or no internet right now
            if attempt == RETRIES - 1:
                raise StorageError(f"failed after {RETRIES} tries: {exc}") from exc
            print(f"try {attempt + 1} failed ({exc}); retrying in {WAIT_SECONDS // 60} min", flush=True)
            time.sleep(WAIT_SECONDS)


def upload(paths: list[str]) -> None:
    drive = _drive()
    folder = _retry(lambda: _folder(drive))
    target = GoogleDriveStorage.__new__(GoogleDriveStorage)
    target.__dict__.update(drive.__dict__, folder_id=folder)
    for p in map(Path, paths):
        if not p.name.startswith(PREFIX):
            raise SystemExit(f"{p.name}: backup copies must be named {PREFIX}...")
        _retry(lambda: target.put(p.name, p.read_bytes(), "application/octet-stream"))
        print(f"uploaded {p.name} ({p.stat().st_size // 1024} KB)")
    cutoff = datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)
    try:  # the upload succeeded; old copies are simply removed on a later night if this fails
        for f in _list(drive, f"'{folder}' in parents and trashed = false and name contains '{PREFIX}'"):
            created = datetime.fromisoformat(f["createdTime"].replace("Z", "+00:00"))
            if f["name"].startswith(PREFIX) and created < cutoff:
                drive.delete("gdrive/" + f["id"])
                print(f"removed old copy {f['name']}")
    except (StorageError, httpx.HTTPError) as exc:
        print(f"warning: could not remove old copies this time ({exc})")


def main(argv: list[str]) -> int:
    try:
        if argv == ["--list"]:
            drive = _drive()
            for f in sorted(_list(drive, f"'{_folder(drive)}' in parents and trashed = false"), key=lambda f: f["name"]):
                print(f"{f['createdTime'][:16]}  {int(f.get('size', 0)) // 1024:>8} KB  {f['name']}")
            return 0
        if len(argv) == 3 and argv[0] == "--download":
            drive = _drive()
            match = [f for f in _list(drive, f"'{_folder(drive)}' in parents and trashed = false")
                     if f["name"] == argv[1]]
            if not match:
                print(f"No copy named {argv[1]}.")
                return 1
            Path(argv[2]).write_bytes(drive.read("gdrive/" + match[0]["id"]))
            print(f"saved {argv[2]}")
            return 0
        if argv and not argv[0].startswith("-"):
            upload(argv)
            return 0
    except (StorageError, httpx.HTTPError) as exc:
        print(f"Off-site backup failed: {exc}", file=sys.stderr)
        return 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
