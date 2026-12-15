"""Document storage: local folder and Google Drive (against a fake Drive API)."""
import json

import httpx
import pytest

from app.api.v1.admin_documents import get_storage
from app.main import app
from app.storage import DocumentStorage, GoogleDriveStorage, LocalStorage, StorageError
from tests.test_documents import PAPER, upload
from tests.test_questions import admin  # noqa: F401  (fixture)

FOLDER = "1AbCdEfGhIjKlMnOpQrStUv"


class FakeDrive:
    """Just enough of the Drive v3 API: token refresh, resumable upload, download, delete."""

    def __init__(self):
        self.files: dict[str, dict] = {}
        self.token_calls = 0
        self.fail_token = False

    def handler(self, request: httpx.Request) -> httpx.Response:
        url = request.url
        if url.host == "oauth2.googleapis.com":
            self.token_calls += 1
            if self.fail_token:
                return httpx.Response(400, json={"error": "invalid_grant"})
            return httpx.Response(200, json={"access_token": "tok", "expires_in": 3600})
        if request.headers.get("authorization") != "Bearer tok" and url.host != "upload.session":
            return httpx.Response(401)
        if request.method == "POST" and url.path == "/upload/drive/v3/files":
            meta = json.loads(request.content)
            assert url.params["uploadType"] == "resumable" and meta["parents"] == [FOLDER]
            return httpx.Response(200, headers={"location": f"https://upload.session/{meta['name']}"})
        if request.method == "PUT" and url.host == "upload.session":
            file_id = f"file{len(self.files) + 1:08d}"
            self.files[file_id] = {"name": url.path.lstrip("/"), "data": request.content}
            return httpx.Response(200, json={"id": file_id})
        file_id = url.path.rsplit("/", 1)[-1]
        if file_id not in self.files:
            return httpx.Response(404)
        if request.method == "GET":
            return httpx.Response(200, content=self.files[file_id]["data"])
        if request.method == "DELETE":
            del self.files[file_id]
            return httpx.Response(204)
        return httpx.Response(400)


@pytest.fixture()
def drive(tmp_path):
    fake = FakeDrive()
    token = tmp_path / "gdrive_token.json"
    token.write_text(json.dumps({"client_id": "id", "client_secret": "secret", "refresh_token": "refresh"}))
    storage = GoogleDriveStorage(FOLDER, token, client=httpx.Client(transport=httpx.MockTransport(fake.handler)))
    return fake, storage


def test_drive_put_read_delete(drive):
    fake, storage = drive
    key = storage.put("pyq_paper/GATE_AG/2024/" + "a" * 32 + ".pdf", PAPER, "application/pdf")
    assert key.startswith("gdrive/") and storage.path(key) is None
    assert next(iter(fake.files.values()))["name"] == "pyq_paper__GATE_AG__2024__" + "a" * 32 + ".pdf"
    assert storage.read(key) == PAPER
    storage.delete(key)
    storage.delete(key)  # already gone: fine
    with pytest.raises(StorageError, match="missing"):
        storage.read(key)
    assert fake.token_calls == 1  # the access token is reused


def test_drive_errors_are_explained(drive, tmp_path):
    fake, storage = drive
    with pytest.raises(StorageError):
        storage.read("gdrive/../../etc")
    fake.fail_token = True
    storage._access = None
    with pytest.raises(StorageError, match="gdrive_auth"):
        storage.read("gdrive/file00000001")
    with pytest.raises(StorageError, match="not connected"):
        GoogleDriveStorage(FOLDER, tmp_path / "missing.json")._token()
    with pytest.raises(StorageError):
        GoogleDriveStorage("", tmp_path / "x.json")


def test_documents_go_to_drive_and_old_local_files_still_work(admin, drive, tmp_path):
    fake, gdrive = drive
    local = LocalStorage(admin["env"]["settings"].documents_dir)
    c = admin["client"]
    old = upload(c, title="Stored locally").json()  # uploaded before switching

    app.dependency_overrides[get_storage] = lambda: DocumentStorage(local, gdrive, use_drive=True)
    try:
        doc = upload(c, data=PAPER + b"\n%drive copy", title="Stored in Drive").json()
        assert len(fake.files) == 1
        f = c.get(f"/api/v1/admin/documents/{doc['public_id']}/file")
        assert f.status_code == 200 and f.content.endswith(b"%drive copy")
        assert f.headers["cache-control"] == "private, no-store"
        assert c.get(f"/api/v1/admin/documents/{old['public_id']}/file").content == PAPER
        assert len(c.post(f"/api/v1/admin/documents/{doc['public_id']}/extract").json()["candidates"]) == 2
        assert c.delete(f"/api/v1/admin/documents/{doc['public_id']}").status_code == 204
        assert fake.files == {}
    finally:
        app.dependency_overrides.pop(get_storage, None)


def test_upload_reports_drive_failures(admin, drive):
    fake, gdrive = drive
    fake.fail_token = True
    app.dependency_overrides[get_storage] = lambda: DocumentStorage(LocalStorage("unused"), gdrive, use_drive=True)
    try:
        r = upload(admin["client"])
        assert r.status_code == 502 and "Google Drive" in r.json()["detail"]
        assert admin["client"].get("/api/v1/admin/documents").json() == []  # nothing half-saved
    finally:
        app.dependency_overrides.pop(get_storage, None)
