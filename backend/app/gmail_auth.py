"""Connect the site to a Gmail account for sending login codes (one time, on the server).

    python -m app.gmail_auth path/to/client_secret.json "AgriEngg Tests <address@gmail.com>"

Opens Google's sign-in in the browser: sign in as that Gmail account and allow "Send email on your behalf".
Only that permission is asked for (gmail.send): the site cannot read the mailbox. Saves the client id, secret
and refresh token to GMAIL_TOKEN_FILE (default data/gmail_token.json, never committed; readable by this user
only), then sends a test email to the account itself. Then set OTP_DELIVERY=gmail and GMAIL_FROM.
Remove access at any time: Google Account → Security → Third-party apps → remove the app.
"""
import base64
import hashlib
import json
import os
import secrets
import sys
import urllib.parse
import webbrowser
from email.utils import parseaddr
from pathlib import Path

import httpx

from app.auth.delivery import GmailOtpSender
from app.core.config import get_settings
from app.gdrive_auth import AUTH_URL, _client, _wait_for_code
from app.storage import TOKEN_URL

SCOPE = "https://www.googleapis.com/auth/gmail.send"


def main(argv: list[str]) -> int:
    if len(argv) != 2 or "@" not in parseaddr(argv[1])[1]:
        print(__doc__)
        return 1
    sender = argv[1]
    address = parseaddr(sender)[1]
    settings = get_settings()
    client_id, client_secret = _client(argv[0])
    state = secrets.token_urlsafe(16)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    _, port, done, ctx = _wait_for_code(state)
    redirect = f"http://127.0.0.1:{port}"
    url = AUTH_URL + "?" + urllib.parse.urlencode({
        "client_id": client_id, "redirect_uri": redirect, "response_type": "code", "scope": SCOPE,
        "access_type": "offline", "prompt": "consent", "state": state, "login_hint": address,
        "code_challenge": challenge, "code_challenge_method": "S256"})
    print(f"Opening Google sign-in: sign in as {address}. If no browser opens, visit:\n\n{url}\n", flush=True)
    webbrowser.open(url)
    if not done.wait(timeout=900):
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
    if SCOPE not in r.json().get("scope", ""):
        print("Google did not grant 'send email': tick the permission box on the consent screen and run this again.")
        return 1
    path = Path(settings.gmail_token_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump({"client_id": client_id, "client_secret": client_secret,
                   "refresh_token": r.json()["refresh_token"]}, f)
    print(f"Saved the Gmail login to {path}.")
    GmailOtpSender(str(path), sender, settings.business_name).send("email", address, "000000")
    print(f"Test email sent to {address} (code 000000). Set OTP_DELIVERY=gmail and GMAIL_FROM, then restart the API.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
