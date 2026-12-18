"""Copy encrypted backup files off this machine, into a "site-backups" folder inside the Google Drive folder.

    python -m app.offsite_backup FILE [FILE ...]     upload, then remove copies older than KEEP_DAYS
    python -m app.offsite_backup --list              list the copies in Drive
    python -m app.offsite_backup --download NAME OUT download one copy

Files must already be encrypted (deploy/backup scripts use `openssl enc -aes-256-cbc -pbkdf2`). Only files
whose names start with "agriengg-backup-" are ever deleted, and only inside the site-backups folder.
"""
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.core.config import get_settings
from app.storage import DRIVE_API, GoogleDriveStorage, StorageError

FOLDER_NAME = "site-backups"
PREFIX = "agriengg-backup-"
KEEP_DAYS = 14
FOLDER_MIME = "application/vnd.google-apps.folder"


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


def upload(paths: list[str]) -> None:
    drive = _drive()
    folder = _folder(drive)
    target = GoogleDriveStorage.__new__(GoogleDriveStorage)
    target.__dict__.update(drive.__dict__, folder_id=folder)
    for p in map(Path, paths):
        if not p.name.startswith(PREFIX):
            raise SystemExit(f"{p.name}: backup copies must be named {PREFIX}...")
        for attempt in range(3):
            try:
                target.put(p.name, p.read_bytes(), "application/octet-stream")
                break
            except StorageError:
                if attempt == 2:
                    raise
                time.sleep(30)
        print(f"uploaded {p.name} ({p.stat().st_size // 1024} KB)")
    cutoff = datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)
    for f in _list(drive, f"'{folder}' in parents and trashed = false and name contains '{PREFIX}'"):
        created = datetime.fromisoformat(f["createdTime"].replace("Z", "+00:00"))
        if f["name"].startswith(PREFIX) and created < cutoff:
            drive.delete("gdrive/" + f["id"])
            print(f"removed old copy {f['name']}")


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
    except StorageError as exc:
        print(f"Off-site backup failed: {exc}", file=sys.stderr)
        return 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
