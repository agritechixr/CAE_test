"""The admin's daily summary email: what happened on the site in the last 24 hours, and what needs a look.

Run once a day (LaunchAgent com.agriengg.summary, 8:00): `python -m app.summary`. Sent to OWNER_EMAILS
(or the site inbox when none is set). `--print` shows it without sending.
"""
import html
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.csv_store import CsvUserStore
from app.contact import send_notice
from app.core import clock
from app.core.config import Settings
from app.models import Attempt, ContactMessage, Examination, ExamNotice, MockTest, Order, PageView, QuestionReport
from app.models.enums import AttemptStatus, OrderStatus, ReportStatus


@dataclass
class Summary:
    since: datetime
    signups: list[str] = field(default_factory=list)  # "Name (exam)" of new students
    logins: int = 0
    visitors: int = 0
    page_views: int = 0
    orders: list[str] = field(default_factory=list)  # "Pack — ₹amount"
    revenue_paise: int = 0
    tests_started: int = 0
    tests_finished: int = 0
    new_reports: int = 0
    open_reports: int = 0
    new_messages: int = 0
    open_messages: int = 0
    pending_notices: int = 0
    total_students: int = 0
    week: list[tuple[str, str]] = field(default_factory=list)  # the last 7 days, (what, count)


def _iso_after(value: str, since: datetime) -> bool:
    try:
        return bool(value) and clock.aware(datetime.fromisoformat(value)) >= since
    except ValueError:
        return False


def collect(db: Session, users: CsvUserStore, now: datetime | None = None) -> Summary:
    now = now or clock.now()
    since = now - timedelta(hours=24)
    s = Summary(since=since)
    people = users.all()
    students = [u for u in people if u.role in ("student", "tester")]  # testers are early users: counted
    s.total_students = len(students)
    s.signups = [f"{u.name}" + (f" ({u.primary_exam or u.exam_codes.split(';')[0]})" if u.exam_codes else "")
                 for u in students if _iso_after(u.created_at, since)]
    s.logins = sum(1 for u in students if _iso_after(u.last_login_at, since))
    s.visitors = db.scalar(select(func.count(func.distinct(PageView.visitor_id))).where(PageView.created_at >= since)) or 0
    s.page_views = db.scalar(select(func.count()).select_from(PageView).where(PageView.created_at >= since)) or 0
    for o in db.scalars(select(Order).where(Order.status == OrderStatus.PAID, Order.paid_at >= since,
                                            Order.provider != "fake")):
        s.orders.append(f"{o.series_title or 'Test series'} — ₹{o.amount_paise / 100:,.0f}")
        s.revenue_paise += o.amount_paise
    s.tests_started = db.scalar(select(func.count()).select_from(Attempt).where(Attempt.started_at >= since)) or 0
    s.tests_finished = db.scalar(select(func.count()).select_from(Attempt).where(
        Attempt.submitted_at >= since, Attempt.status != AttemptStatus.IN_PROGRESS)) or 0
    s.new_reports = db.scalar(select(func.count()).select_from(QuestionReport).where(QuestionReport.created_at >= since)) or 0
    s.open_reports = db.scalar(select(func.count()).select_from(QuestionReport).where(
        QuestionReport.status == ReportStatus.OPEN)) or 0
    s.new_messages = db.scalar(select(func.count()).select_from(ContactMessage).where(ContactMessage.created_at >= since)) or 0
    s.open_messages = db.scalar(select(func.count()).select_from(ContactMessage).where(ContactMessage.handled.is_(False))) or 0
    s.pending_notices = db.scalar(select(func.count()).select_from(ExamNotice).where(ExamNotice.status == "pending")) or 0
    s.week = week(db, students, now)
    return s


PREPARING_LABEL = {"GATE": "GATE", "ICAR": "ICAR", "STATE_PCS": "State PCS", "PSU": "PSU", "OTHER": "Others"}


def week(db: Session, students: list, now: datetime) -> list[tuple[str, str]]:
    """The last 7 days at a glance: sign-ups by what they prepare for, how tests ended, the busiest exams."""
    since = now - timedelta(days=7)
    new = [u for u in students if _iso_after(u.created_at, since)]
    goals: dict[str, int] = {}
    for u in new:
        label = PREPARING_LABEL.get(u.preparing, "Not said")
        goals[label] = goals.get(label, 0) + 1
    started = db.execute(select(Attempt.status, func.count()).where(Attempt.started_at >= since)
                         .group_by(Attempt.status)).all()
    by = {st: n for st, n in started}
    total = sum(by.values())
    done, auto = by.get(AttemptStatus.SUBMITTED, 0), by.get(AttemptStatus.AUTO_SUBMITTED, 0)
    open_ = by.get(AttemptStatus.IN_PROGRESS, 0)
    busy = db.execute(select(Examination.short_name, func.count()).select_from(Attempt)
                      .join(MockTest, MockTest.id == Attempt.mock_test_id)
                      .join(Examination, Examination.id == MockTest.examination_id)
                      .where(Attempt.started_at >= since).group_by(Examination.short_name)
                      .order_by(func.count().desc()).limit(5)).all()
    pct = f" ({round(100 * done / total)}% submitted by the student)" if total else ""
    return [
        ("New students", f"{len(new)}" + (": " + ", ".join(f"{k} {v}" for k, v in
                                                          sorted(goals.items(), key=lambda kv: -kv[1])) if new else "")),
        ("Tests started", f"{total}: {done} submitted, {auto} ran out of time, {open_} still unfinished{pct}"),
        ("Busiest exams", ", ".join(f"{name} {n}" for name, n in busy) or "none"),
    ]


def to_do(s: Summary) -> list[tuple[str, str]]:
    """(what to do, admin page) for things waiting on the admin."""
    items = []
    if s.open_reports:
        items.append((f"{s.open_reports} question report(s) to check", "/admin/reports"))
    if s.open_messages:
        items.append((f"{s.open_messages} message(s) to answer", "/admin/messages"))
    if s.pending_notices:
        items.append((f"{s.pending_notices} exam notification(s) waiting for approval", "/admin/notices"))
    return items


def lines(s: Summary) -> list[tuple[str, str]]:
    return [
        ("New students", f"{len(s.signups)}" + (f": {', '.join(s.signups[:15])}" + (" …" if len(s.signups) > 15 else "")
                                               if s.signups else "")),
        ("Students who logged in", str(s.logins)),
        ("Visitors (pages viewed)", f"{s.visitors} ({s.page_views})"),
        ("Purchases", f"{len(s.orders)}, ₹{s.revenue_paise / 100:,.0f}" + (f": {'; '.join(s.orders)}" if s.orders else "")),
        ("Tests started / finished", f"{s.tests_started} / {s.tests_finished}"),
        ("New question reports", str(s.new_reports)),
        ("New contact messages", str(s.new_messages)),
        ("Students in all", str(s.total_students)),
    ]


def message(settings: Settings, s: Summary, now: datetime | None = None) -> EmailMessage | None:
    owners = [e.strip() for e in settings.owner_emails.split(",") if e.strip()]
    to = owners or [settings.contact_inbox or settings.smtp_username]
    if not (settings.smtp_host and settings.smtp_from and any(to)):
        return None
    site = settings.site_url.rstrip("/")
    day = (now or clock.now()).strftime("%d %b %Y")
    msg = EmailMessage()
    msg["Subject"] = f"{settings.business_name}: daily summary, {day}" + \
        (f" — {len(s.signups)} new, ₹{s.revenue_paise / 100:,.0f}" if s.signups or s.revenue_paise else "")
    msg["From"] = settings.smtp_from
    msg["To"] = ", ".join(t for t in to if t)
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=settings.smtp_from.rpartition("@")[2].rstrip(">") or None)
    todo = to_do(s)
    text = ["Last 24 hours:", ""] + [f"- {k}: {v}" for k, v in lines(s)] + [""]
    if s.week:
        text += ["Last 7 days:", ""] + [f"- {k}: {v}" for k, v in s.week] + [""]
    text += (["Needs your attention:"] + [f"- {t}: {site}{p}" for t, p in todo]) if todo else ["Nothing is waiting for you."]
    text += ["", f"Admin overview: {site}/admin/overview", f"— {settings.business_name}"]
    msg.set_content("\n".join(text))
    rows = "".join(f"<tr><td style='padding:4px 12px 4px 0;color:#5b665b'>{html.escape(k)}</td>"
                   f"<td style='padding:4px 0'><b>{html.escape(v)}</b></td></tr>" for k, v in lines(s))
    week_rows = "".join(f"<tr><td style='padding:4px 12px 4px 0;color:#5b665b'>{html.escape(k)}</td>"
                        f"<td style='padding:4px 0'><b>{html.escape(v)}</b></td></tr>" for k, v in s.week)
    attention = ("<p><b>Needs your attention</b></p><ul>" + "".join(
        f"<li><a href='{html.escape(site + p)}'>{html.escape(t)}</a></li>" for t, p in todo) + "</ul>") if todo \
        else "<p>Nothing is waiting for you.</p>"
    msg.add_alternative(
        f"<!DOCTYPE html><html><body style='font-family:Arial,sans-serif;color:#1f2a1f'>"
        f"<p><b>Last 24 hours</b></p><table>{rows}</table>"
        + (f"<p><b>Last 7 days</b></p><table>{week_rows}</table>" if s.week else "") + f"{attention}"
        f"<p><a href='{html.escape(site)}/admin/overview'>Open the admin overview</a></p></body></html>",
        subtype="html")
    return msg


if __name__ == "__main__":
    from app.core.config import get_settings
    from app.core.db import SessionLocal
    settings = get_settings()
    with SessionLocal() as session:
        summary = collect(session, CsvUserStore(settings.users_csv_path))
    if "--print" in sys.argv:
        for k, v in lines(summary):
            print(f"{k}: {v}")
        for k, v in summary.week:
            print(f"7 days · {k}: {v}")
        for t, p in to_do(summary):
            print(f"TO DO: {t} ({p})")
        sys.exit(0)
    msg = message(settings, summary)
    if msg is None:
        print("Email is not set up (SMTP_HOST, SMTP_FROM): nothing sent.")
        sys.exit(1)
    if not send_notice(settings, msg):
        print("Sending failed: see the log above.")
        sys.exit(1)
    print(f"Sent the daily summary to {len(msg['To'].split(','))} address(es).")
