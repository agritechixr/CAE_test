from datetime import datetime

import httpx

from app import watchdog
from app.core.config import Settings

NOW = datetime(2026, 12, 25, 10, 0)


def client(down: set[str]) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if any(part in str(request.url) for part in down):
            raise httpx.ConnectError("refused", request=request)
        return httpx.Response(200, text="ok")
    return httpx.Client(transport=httpx.MockTransport(handler))


def setup():
    settings = Settings(secret_key="x" * 40, site_url="https://example.in")
    sent, restarted = [], []
    mailer = lambda s, subject, body: sent.append((subject, body)) or True  # noqa: E731
    restarter = lambda label: restarted.append(label) or True  # noqa: E731
    return settings, sent, restarted, mailer, restarter


def test_all_good_does_nothing():
    settings, sent, restarted, mailer, restarter = setup()
    state = {}
    assert watchdog.run(settings, state, client(set()), NOW, restarter=restarter, mailer=mailer) == []
    assert sent == [] and restarted == []


def test_restarts_first_then_emails_when_it_stays_down_then_says_when_back():
    settings, sent, restarted, mailer, restarter = setup()
    state = {}
    watchdog.run(settings, state, client({"localhost:3000"}), NOW, restarter=restarter, mailer=mailer)
    assert restarted == ["com.agriengg.frontend"] and sent == []  # one failure: restart only, no email yet
    watchdog.run(settings, state, client({"localhost:3000"}), NOW, restarter=restarter, mailer=mailer)
    assert restarted == ["com.agriengg.frontend"]  # not restarted again and again
    assert len(sent) == 1 and sent[0][0] == "Website problem: Website (this computer)"
    watchdog.run(settings, state, client({"localhost:3000"}), NOW, restarter=restarter, mailer=mailer)
    assert len(sent) == 1  # one email per problem, not one every 5 minutes
    watchdog.run(settings, state, client(set()), NOW, restarter=restarter, mailer=mailer)
    assert sent[-1][0] == "Website working again" and "down_since" not in state


def test_backup_failure_is_reported_once_a_day(tmp_path):
    settings, sent, _, mailer, restarter = setup()
    status = tmp_path / "offsite-last.txt"
    status.write_text("2026-12-25 03:30:09 FAILED: Google Drive refused the saved login\n")
    state = {}
    for _ in range(3):
        watchdog.run(settings, state, client(set()), NOW, status, restarter=restarter, mailer=mailer)
    assert [s for s, _ in sent] == ["Off-site backup failed"]
    assert "refused the saved login" in sent[0][1]
    status.write_text("2026-12-26 03:00:09 ok: agriengg-backup-20261226.tar.enc\n")
    watchdog.run(settings, state, client(set()), datetime(2026, 12, 26, 9), status, restarter=restarter, mailer=mailer)
    assert len(sent) == 1 and "backup_warned" not in state


def test_old_backup_counts_as_a_problem(tmp_path):
    status = tmp_path / "offsite-last.txt"
    status.write_text("2026-12-20 03:00:09 ok: agriengg-backup-20261220.tar.enc\n")
    assert "last good copy" in watchdog.backup_problem(status, NOW)
    assert watchdog.backup_problem(tmp_path / "missing.txt", NOW) == "the backup job has not reported yet"
