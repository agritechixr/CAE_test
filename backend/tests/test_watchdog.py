from datetime import datetime

import httpx
import pytest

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


@pytest.fixture(autouse=True)
def no_real_side_effects(monkeypatch):
    """Never read this computer's network or start the real site check from a test."""
    monkeypatch.setattr(watchdog, "network", lambda: None)
    monkeypatch.setattr(watchdog, "verify_site", lambda: False)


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
    assert restarted == ["com.agriengg.frontend"] and sent == []  # not restarted again and again
    watchdog.run(settings, state, client({"localhost:3000"}), NOW, restarter=restarter, mailer=mailer)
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


def timed(seconds: dict[str, float]):
    """A probe that answers at once, except the URLs given, which take that many seconds."""
    return lambda http, url: (None, next((t for part, t in seconds.items() if part in url), 0.1))


def test_a_slow_public_site_is_emailed_after_three_slow_rounds_and_then_checked_in_full():
    settings, sent, restarted, mailer, restarter = setup()
    state, checks = {}, []
    slow = timed({"example.in/": 12.0})
    for _ in range(2):
        watchdog.run(settings, state, client(set()), NOW, restarter=restarter, mailer=mailer, clock_probe=slow)
    assert sent == [] and restarted == []  # lag alone restarts nothing
    watchdog.run(settings, state, client(set()), NOW, restarter=restarter, mailer=mailer, clock_probe=slow)
    assert len(sent) == 1 and sent[0][0].startswith("Website slow: Public") and "12.0 s" in sent[0][1]
    watchdog.run(settings, state, client(set()), NOW, restarter=restarter, mailer=mailer, clock_probe=timed({}),
                 verifier=lambda: checks.append(1) or True)
    assert sent[-1][0] == "Website working again" and "site check has started" in sent[-1][1] and checks == [1]


def test_after_a_network_change_a_lagging_tunnel_is_restarted_once_and_the_email_says_so():
    settings, sent, restarted, mailer, restarter = setup()
    state = {}
    nets = iter(["en0 via 192.168.1.1", "en1 via 172.20.10.1", "en1 via 172.20.10.1", "en1 via 172.20.10.1"])
    slow = timed({"example.in/": 15.0})
    watchdog.run(settings, state, client(set()), NOW, restarter=restarter, mailer=mailer, net=lambda: next(nets))
    for _ in range(3):
        watchdog.run(settings, state, client(set()), NOW, restarter=restarter, mailer=mailer, net=lambda: next(nets),
                     clock_probe=slow)
    assert restarted == ["com.agriengg.tunnel"]
    assert len(sent) == 1 and "network changed" in sent[0][1] and "en1 via 172.20.10.1" in sent[0][1]


def test_a_problem_that_could_not_be_emailed_is_reported_when_the_internet_is_back():
    settings, sent, restarted, mailer, restarter = setup()
    state, checks = {}, []
    offline = lambda s, subject, body: False  # noqa: E731  (no internet: nothing can be sent)
    for _ in range(4):
        watchdog.run(settings, state, client({"example.in"}), NOW, restarter=restarter, mailer=offline)
    assert state["unsent_since"].startswith("2026-12-25T10:00")
    watchdog.run(settings, state, client(set()), NOW, restarter=restarter, mailer=mailer,
                 verifier=lambda: checks.append(1) or True)
    assert [x[0] for x in sent] == ["Website working again"] and "no email could be sent" in sent[0][1]
    assert checks == [1] and "unsent_since" not in state
