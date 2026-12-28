"""The weekly email to students: tests opened this week in their exams, the chapters their recent results show
as weak, new exam notifications, and the daily quiz.

Run on Sunday mornings (LaunchAgent com.agriengg.weekly): `python -m app.weekly`. Only students with a verified
email who have not turned it off; never twice in six days; nothing is sent to a student with nothing new.
`--print` shows every email without sending; `--to ADDRESS` sends only that account's email, even an admin's, and
even if one went this week (a test run: `--to you@… --print` to only look).
On the first Sunday of a month, students away for a week get a short reminder instead (app/reminder.py);
`--reminder` with `--to` shows or sends that one.
Every email has a link that turns it off (also one-click from the mail app, the List-Unsubscribe header).
"""
import hashlib
import hmac
import html
import sys
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app import reminder
from app.auth.csv_store import CsvUserStore, UserRecord
from app.contact import send_notice
from app.core import clock
from app.core.config import Settings
from app.mocktests import analytics, engine
from app.models import Attempt, EmailPref, Examination, ExamNotice, MockTest
from app.models.enums import MockTestKind, PublishStatus
from app.owner.stats import last_visits

WEEK = timedelta(days=7)
RESULTS_FROM = timedelta(days=60)  # weak chapters: results of the last 60 days
MAX_ATTEMPTS = 15
WEAK_SHOWN = 4
GAP_SECONDS = 2.0  # between emails: a slow, steady trickle the mail server will not mind
KIND_WORD = {MockTestKind.FULL_LENGTH: "Full mock", MockTestKind.PREVIOUS_YEAR: "Previous-year paper",
             MockTestKind.TOPIC_WISE: "Chapter test", MockTestKind.SUBJECT_WISE: "Subject test"}


def token(settings: Settings, user_id: str) -> str:
    """Proves an unsubscribe link came from our email (no login needed to turn the email off)."""
    return hmac.new(settings.secret_key.encode(), f"weekly-email:{user_id}".encode(), hashlib.sha256).hexdigest()[:32]


def token_ok(settings: Settings, user_id: str, value: str) -> bool:
    return hmac.compare_digest(token(settings, user_id), value or "")


@dataclass
class Weak:
    name: str  # chapter (or subject when the question has no chapter)
    exam_code: str
    accuracy: float | None
    score_pct: float


@dataclass
class Weekly:
    user: UserRecord
    exams: list[str]  # short names
    new_tests: list[tuple[str, str, str]] = field(default_factory=list)  # (exam short name, kind word, title)
    new_test_exams: list[str] = field(default_factory=list)  # exam codes with new tests
    weak: list[Weak] = field(default_factory=list)
    notices: list[ExamNotice] = field(default_factory=list)
    tests_this_week: int = 0

    @property
    def worth_sending(self) -> bool:
        return bool(self.new_tests or self.weak or self.notices)


NO_MAIL_DOMAINS = ("@example.com", "@example.org", "@example.net")  # test accounts: these addresses never receive mail


def recipients(users: CsvUserStore) -> list[UserRecord]:
    return [u for u in users.all() if u.role in ("student", "tester") and u.is_active and u.email and u.email_verified_at
            and not u.email.lower().endswith(NO_MAIL_DOMAINS)]


def _weak(db: Session, user_id: str, codes: dict[int, str], now: datetime) -> tuple[list[Weak], int]:
    attempts = list(db.scalars(select(Attempt).where(
        Attempt.user_id == uuid.UUID(user_id), Attempt.status.in_(engine.FINISHED),
        Attempt.submitted_at >= now - RESULTS_FROM).order_by(Attempt.submitted_at.desc()).limit(MAX_ATTEMPTS)))
    this_week = sum(1 for a in attempts if clock.aware(a.submitted_at) >= now - WEEK)
    labels = analytics.ExamLabels(db)
    rows: list[tuple[str, analytics.Row]] = []
    for a in attempts:
        test = engine.load_test(db, a.mock_test_id)
        if not engine.answers_released(test):  # the result is not out yet: it says nothing until it is
            continue
        code = codes.get(test.examination_id, "")
        rows += [(code, r) for r in analytics.rows(db, a, test, labels)]
    out = []
    for code in dict.fromkeys(c for c, _ in rows):
        mine = [r for c, r in rows if c == code]
        for b in analytics.breakdown(mine, lambda r: r.topic or r.subject, with_level=True):
            if b.level == "weak":
                out.append(Weak(name=b.name, exam_code=code, accuracy=b.accuracy,
                                score_pct=round(float(b.score) * 100 / float(b.max_score), 1) if b.max_score else 0.0))
    out.sort(key=lambda w: w.score_pct)
    return out[:WEAK_SHOWN], this_week


def my_exams(db: Session, user: UserRecord) -> list[Examination]:
    exams = {e.id: e for e in db.scalars(select(Examination).where(Examination.is_active))}
    codes = {i: e.code for i, e in exams.items()}
    chosen = set(user.exam_code_list)
    if not chosen:  # no exam picked at signup: the exams of the tests they took
        taken = db.scalars(select(MockTest.examination_id).join(Attempt, Attempt.mock_test_id == MockTest.id)
                           .where(Attempt.user_id == uuid.UUID(user.id)).distinct())
        chosen = {codes[i] for i in taken if i in codes}
    return [e for e in exams.values() if e.code in chosen]


def collect(db: Session, user: UserRecord, now: datetime | None = None) -> Weekly:
    now = now or clock.now()
    exams = {e.id: e for e in db.scalars(select(Examination).where(Examination.is_active))}
    codes = {i: e.code for i, e in exams.items()}
    mine = my_exams(db, user)
    w = Weekly(user=user, exams=[e.short_name for e in mine])
    if mine:
        opened = db.scalars(select(MockTest).where(
            MockTest.status == PublishStatus.PUBLISHED, MockTest.demo_of_id.is_(None),
            MockTest.examination_id.in_([e.id for e in mine]),
            or_(MockTest.release_at.between(now - WEEK, now),
                (MockTest.release_at.is_(None) | (MockTest.release_at < now - WEEK))
                & MockTest.published_at.between(now - WEEK, now)))
            .order_by(MockTest.examination_id, MockTest.kind, MockTest.title))
        for t in opened:  # opened this week: released this week, or published this week with no later release date
            w.new_tests.append((exams[t.examination_id].short_name, KIND_WORD.get(t.kind, "Test"), t.title))
            w.new_test_exams.append(exams[t.examination_id].code)
        w.new_test_exams = list(dict.fromkeys(w.new_test_exams))
        w.notices = list(db.scalars(select(ExamNotice).where(
            ExamNotice.status == "approved", ExamNotice.exam_code.in_([e.code for e in mine]),
            ExamNotice.decided_at >= now - WEEK).order_by(ExamNotice.decided_at.desc()).limit(5)))
    w.weak, w.tests_this_week = _weak(db, user.id, codes, now)
    return w


def _first_name(name: str) -> str:
    return (name or "").strip().split(" ")[0] or "there"


def unsubscribe_links(settings: Settings, user_id: str) -> tuple[str, str]:
    """The page that turns our emails off, and the mail app's one-click address."""
    site, q = settings.site_url.rstrip("/"), f"u={user_id}&t={token(settings, user_id)}"
    return f"{site}/unsubscribe?{q}", f"{site}/api/v1/email/unsubscribe?{q}"


def new_message(settings: Settings, user: UserRecord, subject: str) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from
    msg["To"] = user.email
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=settings.smtp_from.rpartition("@")[2].rstrip(">") or None)
    msg["List-Unsubscribe"] = f"<{unsubscribe_links(settings, user.id)[1]}>"
    msg["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
    return msg


def message(settings: Settings, w: Weekly, now: datetime | None = None) -> EmailMessage:
    from app.telegram import notice_path  # the notice's own page on the site
    site = settings.site_url.rstrip("/")
    u = w.user
    off, _ = unsubscribe_links(settings, u.id)
    day = (now or clock.now()).strftime("%d %b")
    short = lambda items, n: items[:n] + ([f"… and {len(items) - n} more"] if len(items) > n else [])  # noqa: E731

    text = [f"Hi {_first_name(u.name)},", ""]
    parts_html = [f"<p>Hi {html.escape(_first_name(u.name))},</p>"]
    if w.new_tests:
        lines = short([f"{e}: {k} — {t}" for e, k, t in w.new_tests], 12)
        links = [(f"{site}/mock-tests/{c}", f"Open {c.replace('_', ' ')} tests") for c in w.new_test_exams]
        text += [f"New this week ({len(w.new_tests)}):"] + [f"- {x}" for x in lines] + [f"{lbl}: {url}" for url, lbl in links] + [""]
        parts_html.append(
            f"<p><b>New this week ({len(w.new_tests)})</b></p><ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in lines)
            + "</ul><p>" + " · ".join(f"<a href='{html.escape(url)}'>{html.escape(lbl)}</a>" for url, lbl in links) + "</p>")
    if w.weak:
        lines = [f"{x.name} ({x.exam_code.replace('_', ' ')}): {x.score_pct:g}% of the marks" for x in w.weak]
        text += ["Chapters to work on, from your recent results:"] + [f"- {x}" for x in lines] + \
                [f"Your results and the chapter tests for them: {site}/student", ""]
        parts_html.append(
            "<p><b>Chapters to work on</b>, from your recent results:</p><ul>"
            + "".join(f"<li>{html.escape(x)}</li>" for x in lines)
            + f"</ul><p><a href='{site}/student'>See your results and practise these chapters</a></p>")
    elif w.tests_this_week == 0:
        text += ["You took no test this week. One chapter test takes about 15 minutes.", ""]
        parts_html.append("<p>You took no test this week. One chapter test takes about 15 minutes.</p>")
    if w.notices:
        text += ["Exam notifications:"] + [f"- {n.title}: {site}{notice_path(n)}" for n in w.notices] + [""]
        parts_html.append("<p><b>Exam notifications</b></p><ul>" + "".join(
            f"<li><a href='{html.escape(site + notice_path(n))}'>{html.escape(n.title)}</a></li>" for n in w.notices) + "</ul>")
    text += [f"Daily quiz, 5 free questions: {site}/daily-quiz", "", f"— {settings.business_name}", "",
             f"You get this because you signed up at {site}. Stop these weekly emails: {off}"]
    parts_html.append(
        f"<p>Daily quiz: <a href='{site}/daily-quiz'>5 free previous-year questions</a> every day.</p>"
        f"<p>— {html.escape(settings.business_name)}</p>"
        f"<p style='color:#7a857a;font-size:12px'>You get this because you signed up at {html.escape(site)}. "
        f"<a href='{html.escape(off)}' style='color:#7a857a'>Stop these weekly emails</a>.</p>")

    what = f"{len(w.new_tests)} new test{'s' if len(w.new_tests) != 1 else ''}" if w.new_tests else \
        "your chapters to work on" if w.weak else "exam news"
    msg = new_message(settings, u, f"Your week, {day}: {what}")
    msg.set_content("\n".join(text))
    msg.add_alternative("<!DOCTYPE html><html><body style='font-family:Arial,sans-serif;color:#1f2a1f;line-height:1.5'>"
                        + "".join(parts_html) + "</body></html>", subtype="html")
    return msg


def due(db: Session, user_id: str, now: datetime) -> bool:
    pref = db.get(EmailPref, uuid.UUID(user_id))
    return pref is None or (pref.weekly and (pref.weekly_sent_at is None
                                              or clock.aware(pref.weekly_sent_at) < now - timedelta(days=6)))


def mark_sent(db: Session, user_id: str, now: datetime) -> None:
    pref = db.get(EmailPref, uuid.UUID(user_id)) or EmailPref(user_id=uuid.UUID(user_id), weekly=True)
    pref.weekly_sent_at = now
    db.add(pref)
    db.commit()


def run(db: Session, settings: Settings, users: CsvUserStore, *, only: str | None = None, dry: bool = False,
        remind: bool = False, send=send_notice, gap: float = GAP_SECONDS) -> dict[str, int]:
    now = clock.now()
    counts = {"sent": 0, "reminded": 0, "nothing_new": 0, "skipped": 0, "failed": 0}
    if not dry and not (settings.smtp_host and settings.smtp_from):
        raise SystemExit("Email is not set up (SMTP_HOST, SMTP_FROM): nothing sent.")
    people = [u for u in users.all() if u.email.lower() == only.lower()] if only else recipients(users)  # --to: anyone
    visits = last_visits(db) if reminder.reminder_day(now) and not only else {}
    for u in people:
        if not only and not due(db, u.id, now):
            counts["skipped"] += 1
            continue
        kind = "sent"
        if remind if only else reminder.reminder_day(now) and reminder.away(u, visits, now):
            kind, msg = "reminded", reminder.message(settings, reminder.collect(db, u, my_exams(db, u), now), now)
        else:
            w = collect(db, u, now)
            if not w.worth_sending:
                counts["nothing_new"] += 1
                continue
            msg = message(settings, w, now)
        if dry:
            print("=" * 70, f"\nTo: {msg['To']}\nSubject: {msg['Subject']}\n")
            print(msg.get_body(("plain",)).get_content())
            counts[kind] += 1
            continue
        if send(settings, msg):
            mark_sent(db, u.id, now)
            counts[kind] += 1
            time.sleep(gap)
        else:
            counts["failed"] += 1
    return counts


if __name__ == "__main__":
    from app.core.config import get_settings
    from app.core.db import SessionLocal
    settings = get_settings()
    only = sys.argv[sys.argv.index("--to") + 1] if "--to" in sys.argv else None
    with SessionLocal() as session:
        result = run(session, settings, CsvUserStore(settings.users_csv_path), only=only, dry="--print" in sys.argv,
                     remind="--reminder" in sys.argv)
    print(f"{clock.now():%Y-%m-%d %H:%M} weekly email: " + ", ".join(f"{k} {v}" for k, v in result.items()))
