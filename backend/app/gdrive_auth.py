"""Connect the app to Google Drive (one time, on the server or your computer).

    python -m app.gdrive_auth path/to/client_secret.json

Opens Google's sign-in in the browser, then saves the client id, secret and refresh token
to GDRIVE_TOKEN_FILE (default data/gdrive_token.json, which is never committed) and checks
that GDRIVE_FOLDER_ID can be used. See docs/google-drive-storage.md.
"""
import base64
import hashlib
import http.server
import json
import os
import secrets
import sys
import threading
import urllib.parse
import webbrowser
from pathlib import Path

import httpx

from app.core.config import get_settings
from app.storage import DRIVE_API, TOKEN_URL

SCOPE = "https://www.googleapis.com/auth/drive"
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"


def _client(path: str) -> tuple[str, str]:
    data = json.loads(Path(path).read_text())
    block = data.get("installed") or data.get("web") or data
    if not block.get("client_id") or not block.get("client_secret"):
        raise SystemExit("That file has no client_id / client_secret. Download the OAuth client (Desktop app) JSON.")
    return block["client_id"], block["client_secret"]


def _wait_for_code(state: str) -> tuple[str, int, threading.Event, dict]:
    result: dict = {}
    done = threading.Event()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 (http.server API)
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if query.get("state", [""])[0] != state:
                self.send_response(400)
                self.end_headers()
                return
            result.update({k: v[0] for k, v in query.items()})
            self.send_response(200)
            self.send_header("content-type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<p>Google Drive is connected. You can close this tab.</p>")
            done.set()

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return "", server.server_port, done, {"server": server, "result": result}


def check_folder(token: str, folder_id: str) -> None:
    headers = {"authorization": f"Bearer {token}"}
    r = httpx.get(f"{DRIVE_API}/files/{folder_id}", headers=headers,
                  params={"fields": "id,name,mimeType,capabilities(canAddChildren)", "supportsAllDrives": "true"})
    if r.status_code != 200:
        raise SystemExit(f"Cannot open the folder {folder_id} with this Google account (HTTP {r.status_code}). "
                         "Sign in with the account that owns the folder, or share the folder with it as Editor.")
    info = r.json()
    if info.get("mimeType") != "application/vnd.google-apps.folder":
        raise SystemExit("GDRIVE_FOLDER_ID is not a folder.")
    if not info.get("capabilities", {}).get("canAddChildren"):
        raise SystemExit("This account cannot add files to the folder: share it with this account as Editor.")
    print(f"Folder OK: “{info['name']}”.")
    perms = httpx.get(f"{DRIVE_API}/files/{folder_id}/permissions", headers=headers,
                      params={"fields": "permissions(type,role)", "supportsAllDrives": "true"})
    if perms.status_code == 200 and any(p.get("type") == "anyone" for p in perms.json().get("permissions", [])):
        print("\n*** WARNING: this folder is shared with ANYONE WITH THE LINK. Exam papers uploaded here would be")
        print("*** public. In Google Drive: Share → General access → Restricted.\n")


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 1
    settings = get_settings()
    if not settings.gdrive_folder_id:
        print("Set GDRIVE_FOLDER_ID in backend/.env first (the part after /folders/ in the folder link).")
        return 1
    client_id, client_secret = _client(argv[0])
    state = secrets.token_urlsafe(16)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    _, port, done, ctx = _wait_for_code(state)
    redirect = f"http://127.0.0.1:{port}"
    url = AUTH_URL + "?" + urllib.parse.urlencode({
        "client_id": client_id, "redirect_uri": redirect, "response_type": "code", "scope": SCOPE,
        "access_type": "offline", "prompt": "consent", "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256"})
    print("Opening Google sign-in. If no browser opens, visit:\n\n" + url + "\n")
    webbrowser.open(url)
    if not done.wait(timeout=600):
        print("Timed out waiting for Google sign-in.")
        return 1
    ctx["server"].shutdown()
    result = ctx["result"]
    if "code" not in result:
        print(f"Google sign-in failed: {result.get('error', 'no code returned')}")
        return 1
    r = httpx.post(TOKEN_URL, data={
        "grant_type": "authorization_code", "code": result["code"], "redirect_uri": redirect,
        "client_id": client_id, "client_secret": client_secret, "code_verifier": verifier})
    if r.status_code != 200 or "refresh_token" not in r.json():
        print(f"Could not get a refresh token (HTTP {r.status_code}): {r.text[:300]}")
        return 1
    tokens = r.json()
    check_folder(tokens["access_token"], settings.gdrive_folder_id)

    path = Path(settings.gdrive_token_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)  # readable by this user only
    with os.fdopen(fd, "w") as f:
        json.dump({"client_id": client_id, "client_secret": client_secret,
                   "refresh_token": tokens["refresh_token"]}, f)
    print(f"Saved the Google Drive login to {path}.")
    print("Set DOCUMENTS_STORAGE=gdrive in backend/.env and restart the API: new documents will go to Drive.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
