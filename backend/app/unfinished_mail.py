"""A reminder to finish a test: students who left a test unfinished get one short email about it, a day later.

Run once a day (LaunchAgent com.agriengg.unfinished, 19:00; deploy/install-unfinished-mail.sh):
`python -m app.unfinished_mail`. A test counts when it is still in progress, was last used between 20 hours and
7 days ago, and has time left. Each test is mentioned once (data/unfinished_reminded.json keeps which); a student
with several gets one email listing them. Same recipients as the weekly email: verified email, not turned off
(the link in the email turns both off). `--print` shows the emails without sending or changing anything;
`--to ADDRESS` only that account (even if reminded before).
"""
import html
import json
import sys
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.csv_store import CsvUserStore, UserRecord
from app.contact import send_notice
from app.core import clock
from app.core.config import Settings
from app.mocktests import engine
from app.models import Attempt, EmailPref, Examination, MockTest, MockTestQuestion
from app.models.enums import AttemptStatus
from app.weekly import GAP_SECONDS, _first_name, new_message, recipients, unsubscribe_links

STATE_FILE = Path("data/unfinished_reminded.json")
LEFT_FOR = timedelta(hours=20)  # untouched this long: reminded (the job runs daily, so about a day later)
NOT_AFTER = timedelta(days=7)  # left longer ago than this: no reminder (they have moved on)
KEEP = timedelta(days=60)  # how long the state file remembers a reminded test


@dataclass
class Unfinished:
    attempt_id: uuid.UUID
    title: str
    exam_name: str
    seconds_left: int
    answered: int
    questions: int


def _minutes(seconds: int) -> str:
    m = max(1, round(seconds / 60))
    return f"{m} min" if m < 60 else f"{m // 60} h {m % 60} min" if m % 60 else f"{m // 60} h"


def load_state() -> dict[str, str]:
    try:
        return json.loads(STATE_FILE.read_text())
    except (OSError, ValueError):
        return {}


def save_state(state: dict[str, str], now: datetime) -> None:
    cutoff = now - KEEP
    state = {k: v for k, v in state.items() if datetime.fromisoformat(v) > cutoff}
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1))
    tmp.replace(STATE_FILE)


def collect(db: Session, user_id: str, now: datetime, reminded: dict[str, str], *, dry: bool = False) -> list[Unfinished]:
    """This student's tests to remind about. One left open is paused, as the site would do when they come back
    (not when only looking: `dry`)."""
    rows = db.execute(
        select(Attempt, MockTest, Examination).join(MockTest, MockTest.id == Attempt.mock_test_id)
        .join(Examination, Examination.id == MockTest.examination_id)
        .where(Attempt.user_id == uuid.UUID(user_id), Attempt.status == AttemptStatus.IN_PROGRESS)
        .order_by(Attempt.started_at.desc())).all()
    out = []
    for attempt, test, exam in rows:
        if str(attempt.id) in reminded or attempt.last_activity_at is None:
            continue
        last = clock.aware(attempt.last_activity_at)
        if not (now - NOT_AFTER <= last <= now - LEFT_FOR):
            continue
        deadline = clock.aware(attempt.deadline_at)
        if attempt.paused_at is None and last + timedelta(seconds=engine.AWAY_SECONDS) >= deadline:
            continue  # was there until the end: the site submits it, nothing to finish
        if not dry:
            engine.pause_if_away(db, attempt)
        stopped = clock.aware(attempt.paused_at) if attempt.paused_at is not None else last
        left = int((deadline - stopped).total_seconds())
        if left < 60:
            continue
        questions = db.scalar(select(func.count()).select_from(MockTestQuestion).where(
            MockTestQuestion.mock_test_id == test.id, func.coalesce(MockTestQuestion.removal, "") != engine.DROP))
        answered = engine.answered_count(db, attempt.id)
        out.append(Unfinished(attempt.id, test.title, exam.short_name, left, answered or 0, questions or 0))
    return out


def message(settings: Settings, user: UserRecord, tests: list[Unfinished]):
    site = settings.site_url.rstrip("/")
    off, _ = unsubscribe_links(settings, user.id)
    one = tests[0]
    subject = (f"Your {one.exam_name} test is waiting: {_minutes(one.seconds_left)} left" if len(tests) == 1
               else f"You have {len(tests)} tests to finish")
    name = lambda t: t.title if t.exam_name.lower() in t.title.lower() else f"{t.title} ({t.exam_name})"  # noqa: E731
    lines = [(f"{name(t)}: {_minutes(t.seconds_left)} left, {t.answered} of {t.questions} answered",
              f"{site}/student/test/{t.attempt_id}") for t in tests]
    text = [f"Hi {_first_name(user.name)},", "",
            "You left a test without submitting it. Your answers are saved and the timer stopped when you left,"
            " so you can carry on where you were:", ""]
    text += [f"- {line}\n  Resume: {url}" for line, url in lines]
    text += ["", "Finish it to see your score, your rank and the answers with explanations.", "",
             f"— {settings.business_name}", "", f"Stop these emails: {off}"]
    body = (f"<p>Hi {html.escape(_first_name(user.name))},</p>"
            "<p>You left a test without submitting it. Your answers are saved and the timer stopped when you left, "
            "so you can carry on where you were:</p><ul>"
            + "".join(f"<li>{html.escape(line)}<br><a href='{html.escape(url)}'><b>Resume the test</b></a></li>"
                      for line, url in lines)
            + "</ul><p>Finish it to see your score, your rank and the answers with explanations.</p>"
            f"<p>— {html.escape(settings.business_name)}</p>"
            f"<p style='color:#7a857a;font-size:12px'><a href='{html.escape(off)}' style='color:#7a857a'>"
            "Stop these emails</a>.</p>")
    msg = new_message(settings, user, subject)
    msg.set_content("\n".join(text))
    msg.add_alternative("<!DOCTYPE html><html><body style='font-family:Arial,sans-serif;color:#1f2a1f;"
                        f"line-height:1.5'>{body}</body></html>", subtype="html")
    return msg


def wants_mail(db: Session, user_id: str) -> bool:
    pref = db.get(EmailPref, uuid.UUID(user_id))
    return pref is None or pref.weekly


def run(db: Session, settings: Settings, users: CsvUserStore, *, only: str | None = None, dry: bool = False,
        send=send_notice, gap: float = GAP_SECONDS, state: dict[str, str] | None = None) -> dict[str, int]:
    now = clock.now()
    counts = {"sent": 0, "tests": 0, "failed": 0}
    if not dry and not (settings.smtp_host and settings.smtp_from):
        raise SystemExit("Email is not set up (SMTP_HOST, SMTP_FROM): nothing sent.")
    reminded = load_state() if state is None else state
    people = [u for u in users.all() if u.email.lower() == only.lower()] if only else recipients(users)
    for u in people:
        if not only and not wants_mail(db, u.id):
            continue
        tests = collect(db, u.id, now, {} if only else reminded, dry=dry)
        if not tests:
            continue
        msg = message(settings, u, tests)
        if dry:
            print("=" * 70, f"\nTo: {msg['To']}\nSubject: {msg['Subject']}\n")
            print(msg.get_body(("plain",)).get_content())
        elif send(settings, msg):
            for t in tests:
                reminded[str(t.attempt_id)] = now.isoformat(timespec="seconds")
            time.sleep(gap)
        else:
            counts["failed"] += 1
            continue
        counts["sent"] += 1
        counts["tests"] += len(tests)
    if state is None and not dry:
        save_state(reminded, now)
    return counts


if __name__ == "__main__":
    from app.core.config import get_settings
    from app.core.db import SessionLocal
    settings = get_settings()
    only = sys.argv[sys.argv.index("--to") + 1] if "--to" in sys.argv else None
    with SessionLocal() as session:
        result = run(session, settings, CsvUserStore(settings.users_csv_path), only=only, dry="--print" in sys.argv)
    print(f"{clock.now():%Y-%m-%d %H:%M} unfinished-test email: " + ", ".join(f"{k} {v}" for k, v in result.items()))
