"""Watch the site every few minutes: restart a part that stopped, and email the site inbox when it stays down.

    python -m app.watchdog                      one round of checks (a LaunchAgent runs it every minute)
    python -m app.watchdog --backup-status F    also warn (once a day) when the nightly off-site backup failed
    python -m app.watchdog --test               send a test email to the site inbox

Checks the website and the backend on this machine, and the public address (through the tunnel). A part that
fails is restarted once (macOS LaunchAgent, when its label is known), and an email goes out only when a check
has failed FAILS_BEFORE_EMAIL times in a row (about 3 minutes), so a short restart does not send mail. The public
pages are also timed: slower than SLOW_SECONDS for SLOW_ROUNDS rounds in a row is a problem too (a lagging
connection). When the computer's network changes (another Wi-Fi, a hotspot) that is logged, the tunnel is restarted
if the public pages then fail or lag, and the email says so. When everything works again a second email says so
and the full site check (tools.sitecheck --live --email) runs, so its report follows.
When the whole machine is off this cannot run: the GitHub "uptime" workflow covers that.
State in data/watchdog_state.json.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta
from email.message import EmailMessage
from pathlib import Path

import httpx

from app.contact import send_notice
from app.core.config import Settings, get_settings

STATE_FILE = Path("data/watchdog_state.json")
FAILS_BEFORE_EMAIL = 3
SLOW_SECONDS = 8.0
SLOW_ROUNDS = 3
TUNNEL = "com.agriengg.tunnel"
NETWORK_SETTLED = timedelta(minutes=15)  # a network change is mentioned in emails this long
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


def probe(http: httpx.Client, url: str) -> tuple[str | None, float]:
    """(None when the page answers normally, else what went wrong; seconds it took)."""
    start = time.monotonic()
    try:
        r = http.get(url)
    except httpx.HTTPError as exc:
        return f"no answer ({type(exc).__name__})", time.monotonic() - start
    return (None if r.status_code < 500 else f"error {r.status_code}"), time.monotonic() - start


def network() -> str | None:
    """The computer's way out to the internet: interface and router (changes with another Wi-Fi or a hotspot)."""
    if sys.platform != "darwin":
        return None
    try:
        out = subprocess.run(["route", "-n", "get", "default"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    fields = dict(line.strip().split(": ", 1) for line in out.splitlines() if ": " in line)
    return f"{fields.get('interface', '?')} via {fields.get('gateway', '?')}" if fields else "no network"


def verify_site() -> bool:
    """Start the full live site check in the background; it emails its own report."""
    try:
        subprocess.Popen([sys.executable, "-m", "tools.sitecheck", "--live", "--email"], cwd=Path(__file__).parent.parent,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except OSError:
        return False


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
        backup_status: Path | None = None, restarter=restart, mailer=email, net=network, verifier=verify_site,
        clock_probe=probe) -> list[str]:
    """One round. Returns what it did (for the log); `state` is updated in place."""
    done: list[str] = []
    fails: dict = state.setdefault("fails", {})
    slow: dict = state.setdefault("slow", {})
    problems = []

    here = net()
    changed = here is not None and state.get("network") not in (None, here)
    if changed:
        done.append(f"network changed: {state['network']} -> {here}")
        state["network_changed"] = f"{now:%d %b %H:%M}: {state['network']} -> {here}"
        state["network_changed_at"] = now.isoformat(timespec="seconds")
        state.pop("tunnel_restarted_for", None)
    if here is not None:
        state["network"] = here

    public_trouble = False
    for name, url, label in checks(settings):
        why, seconds = clock_probe(http, url)
        if why is None and name.startswith("Public") and seconds > SLOW_SECONDS:
            slow[name] = slow.get(name, 0) + 1
            public_trouble = True
            if slow[name] >= SLOW_ROUNDS:
                problems.append(f"{name}: slow, {seconds:.1f} s to answer ({slow[name]} checks in a row, {url})")
            fails.pop(name, None)
            continue
        slow.pop(name, None)
        if why is None:
            fails.pop(name, None)
            continue
        public_trouble |= name.startswith("Public")
        fails[name] = fails.get(name, 0) + 1
        if fails[name] == 1 and label:
            done.append(f"{name}: {why}; restarted {label}" if restarter(label) else f"{name}: {why}; restart failed")
        problems.append(f"{name}: {why} (failed {fails[name]} checks in a row, {url})")

    # After a network change the tunnel may hang on to the old connection: restart it once if the public pages suffer.
    recent = state.get("network_changed")
    if public_trouble and recent and state.get("tunnel_restarted_for") != recent:
        state["tunnel_restarted_for"] = recent
        done.append(f"network changed, public pages in trouble: restarted {TUNNEL}" if restarter(TUNNEL)
                    else "network changed, public pages in trouble: tunnel restart failed")

    free_gb = shutil.disk_usage("/").free / 1e9
    disk_low = free_gb < MIN_FREE_GB
    if disk_low:
        problems.append(f"Disk: only {free_gb:.1f} GB free")

    stays_down = any(n >= FAILS_BEFORE_EMAIL for n in fails.values())
    lagging = any(n >= SLOW_ROUNDS for n in slow.values())
    if (stays_down or lagging or disk_low) and not state.get("down_since"):
        kind = "Website problem: " if stays_down or disk_low else "Website slow: "
        first = next(p for p in problems if stays_down or disk_low or "slow" in p)
        note = f"\n\nThe computer's network changed {recent}." if recent else ""
        if mailer(settings, kind + first.split(":")[0],
                  "The watchdog found a problem and could not fix it by restarting:\n\n- " + "\n- ".join(problems)
                  + note + "\n\nIf the computer is asleep or offline, wake it or check the internet connection."):
            state["down_since"] = now.isoformat(timespec="seconds")
            state.pop("unsent_since", None)
            done.append("emailed: problem")
        else:  # no internet on this computer, most likely: say so once it is back
            state.setdefault("unsent_since", now.isoformat(timespec="seconds"))
    elif not problems and not slow and (state.get("down_since") or state.get("unsent_since")):
        emailed, unsent = state.pop("down_since", None), state.pop("unsent_since", None)
        what = (f"problem first emailed {emailed[:16]}" if emailed else
                f"it was down or slow from {unsent[:16].replace('T', ' ')}, when no email could be sent")
        started = verifier()
        mailer(settings, "Website working again",
               f"Everything answers normally again ({what}, back at {now:%Y-%m-%d %H:%M})."
               + ("\n\nThe full site check has started; its report follows in a few minutes." if started else ""))
        done.append("emailed: working again" + ("; site check started" if started else ""))
    at = state.get("network_changed_at")
    if at and now - datetime.fromisoformat(at) > NETWORK_SETTLED and not (problems or slow or fails):
        for key in ("network_changed", "network_changed_at", "tunnel_restarted_for"):
            state.pop(key, None)  # settled on the new network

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
