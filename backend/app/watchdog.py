"""Watch the site every few minutes: restart a part that stopped, and email the site inbox when it stays down.

    python -m app.watchdog                      one round of checks (a LaunchAgent runs it every 5 minutes)
    python -m app.watchdog --backup-status F    also warn (once a day) when the nightly off-site backup failed
    python -m app.watchdog --test               send a test email to the site inbox

Checks the website and the backend on this machine, and the public address (through the tunnel). A part that
fails is restarted once (macOS LaunchAgent, when its label is known), and an email goes out only when a check
has failed twice in a row (about 10 minutes), so a short restart does not send mail. A second email says when
everything works again. When the whole machine is off this cannot run: the GitHub "uptime" workflow covers that.
State in data/watchdog_state.json.
"""
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from email.message import EmailMessage
from pathlib import Path

import httpx

from app.contact import send_notice
from app.core.config import Settings, get_settings

STATE_FILE = Path("data/watchdog_state.json")
FAILS_BEFORE_EMAIL = 2
MIN_FREE_GB = 5
BACKUP_MAX_AGE = timedelta(hours=36)


def checks(settings: Settings) -> list[tuple[str, str, str | None]]:
    """(name, URL, LaunchAgent label to restart it, if any)."""
    site = settings.site_url.rstrip("/")
    return [
        ("Website (this computer)", "http://localhost:3000/", "com.agriengg.frontend"),
        ("Backend (this computer)", "http://localhost:8000/health", "com.agriengg.backend"),
        ("Public website", f"{site}/", "com.agriengg.tunnel"),
        ("Public backend", f"{site}/api/health", None),
    ]


def probe(http: httpx.Client, url: str) -> str | None:
    """None when the page answers normally, else what went wrong."""
    try:
        r = http.get(url)
    except httpx.HTTPError as exc:
        return f"no answer ({type(exc).__name__})"
    return None if r.status_code < 500 else f"error {r.status_code}"


def restart(label: str) -> bool:
    if sys.platform != "darwin":
        return False
    done = subprocess.run(["launchctl", "kickstart", "-k", f"gui/{os.getuid()}/{label}"], capture_output=True)
    return done.returncode == 0


def backup_problem(status_file: Path, now: datetime) -> str | None:
    """The nightly off-site copy (written by the backup job as "<time> ok: …" or "<time> FAILED: …")."""
    try:
        line = status_file.read_text().strip()
        when = datetime.strptime(line[:19], "%Y-%m-%d %H:%M:%S")
    except (OSError, ValueError):
        return "the backup job has not reported yet"
    if " FAILED" in line[19:30]:
        return line[20:].strip()
    if now - when > BACKUP_MAX_AGE:
        return f"the last good copy is from {when:%d %b %H:%M}"
    return None


def email(settings: Settings, subject: str, body: str) -> bool:
    inbox = settings.contact_inbox or settings.smtp_username
    if not (settings.smtp_host and settings.smtp_from and inbox):
        print("email is not set up; would have sent:", subject, flush=True)
        return False
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from
    msg["To"] = inbox
    msg.set_content(body + f"\n\n— the watchdog on the computer that runs {settings.site_url}")
    return send_notice(settings, msg)


def load_state() -> dict:
    try:
        return json.loads(STATE_FILE.read_text())
    except (OSError, ValueError):
        return {}


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1))
    tmp.replace(STATE_FILE)


def run(settings: Settings, state: dict, http: httpx.Client, now: datetime,
        backup_status: Path | None = None, restarter=restart, mailer=email) -> list[str]:
    """One round. Returns what it did (for the log); `state` is updated in place."""
    done: list[str] = []
    fails: dict = state.setdefault("fails", {})
    problems = []
    for name, url, label in checks(settings):
        why = probe(http, url)
        if why is None:
            fails.pop(name, None)
            continue
        fails[name] = fails.get(name, 0) + 1
        if fails[name] == 1 and label:
            done.append(f"{name}: {why}; restarted {label}" if restarter(label) else f"{name}: {why}; restart failed")
        problems.append(f"{name}: {why} (failed {fails[name]} checks in a row, {url})")

    free_gb = shutil.disk_usage("/").free / 1e9
    disk_low = free_gb < MIN_FREE_GB
    if disk_low:
        problems.append(f"Disk: only {free_gb:.1f} GB free")

    stays_down = any(n >= FAILS_BEFORE_EMAIL for n in fails.values())
    if (stays_down or disk_low) and not state.get("down_since"):
        if mailer(settings, "Website problem: " + problems[0].split(":")[0],
                  "The watchdog found a problem and could not fix it by restarting:\n\n- " + "\n- ".join(problems)
                  + "\n\nIf the computer is asleep or offline, wake it or check the internet connection."):
            state["down_since"] = now.isoformat(timespec="seconds")
            done.append("emailed: problem")
    elif not problems and state.get("down_since"):
        since = state.pop("down_since")
        mailer(settings, "Website working again", f"Everything answers normally again (problem first emailed {since[:16]}).")
        done.append("emailed: working again")

    if backup_status is not None:
        issue = backup_problem(backup_status, now)
        today = now.date().isoformat()
        if issue and state.get("backup_warned") != today:
            if mailer(settings, "Off-site backup failed",
                      f"The nightly copy of the site to Google Drive did not work: {issue}\n\nThe backups on this "
                      "computer are still made every night. If Google refused the saved login, connect Drive again "
                      "(backend: python -m app.gdrive_auth data/google_client_secret.json)."):
                state["backup_warned"] = today
                done.append("emailed: backup")
        elif not issue:
            state.pop("backup_warned", None)
    state["last_run"] = now.isoformat(timespec="seconds")
    return done


def main(argv: list[str]) -> int:
    settings = get_settings()
    if argv == ["--test"]:
        ok = email(settings, "Watchdog test", "This is a test email from the website watchdog. Nothing is wrong.")
        print("sent" if ok else "not sent")
        return 0 if ok else 1
    backup = Path(argv[argv.index("--backup-status") + 1]) if "--backup-status" in argv else None
    state = load_state()
    with httpx.Client(timeout=20, follow_redirects=True, headers={"User-Agent": "site-watchdog"}) as http:
        done = run(settings, state, http, datetime.now(), backup)
    save_state(state)
    for line in done:
        print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {line}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
