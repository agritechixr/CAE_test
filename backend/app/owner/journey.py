"""One student's journey for the owner's person page: every page they opened (with readable names), the tests they
started and finished, checkouts, payments, pack access and messages, as one timeline; plus their visits (sessions),
when in the day they are online, what they are interested in, and hints for an offer.

Pages come from the visit statistics (see app/models/visits.py and the privacy policy): logged-in page views, and
page views from the same browser while not logged in (before sign-up or after logging out), marked as such.
Time on site is estimated from the gaps between page views (a gap over SESSION_GAP starts a new visit), so the
last page of each visit counts as one minute.
"""
import re
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.csv_store import UserRecord
from app.models import (Attempt, ContactMessage, Entitlement, Examination, MockTest, Order, PageView, TestSeries)
from app.models.enums import AttemptStatus, OrderStatus
from app.owner.stats import IST, day, iso, parse_iso, utc

SESSION_GAP = timedelta(minutes=30)
LAST_PAGE = timedelta(minutes=1)
MAX_EVENTS = 600
DAYS = 30

PLAIN = {
    "/": "Home page", "/signup": "Sign-up page", "/login": "Login page", "/forgot-password": "Forgot password",
    "/student": "Their dashboard", "/student/profile": "Their profile", "/student/performance": "Their performance",
    "/student/tests": "Their test list", "/student/saved": "Saved questions", "/series": "All packs (prices)",
    "/mock-tests": "Mock tests", "/papers": "Previous-year papers", "/syllabus": "Syllabus", "/exam-info": "Exam info", "/demo": "Free tests",
    "/daily-quiz": "Daily quiz", "/notices": "Exam notifications", "/guides": "Preparation guides",
    "/help": "Help: how it works", "/about": "About us", "/contact": "Contact us", "/sample-result": "Sample result",
    "/practice": "Practice", "/terms": "Terms of use", "/privacy": "Privacy policy", "/refund-policy": "Refund policy",
}
EXAM_SECTIONS = {"mock-tests": "Mock tests", "papers": "Previous-year papers", "syllabus": "Syllabus",
                 "exams": "Exam page", "guides": "Preparation guide", "pyq": "Previous-year questions"}


def _words(s: str) -> str:
    return s.replace("-", " ").replace("_", " ")


class Names:
    """Titles for the slugs and ids that appear in page addresses."""

    def __init__(self, db: Session, attempts: dict[str, str]):
        self.tests = {s: (t, code) for s, t, code in db.execute(
            select(MockTest.slug, MockTest.title, Examination.code)
            .join(Examination, Examination.id == MockTest.examination_id))}
        self.packs = {s: (t, code) for s, t, code in db.execute(
            select(TestSeries.slug, TestSeries.title, Examination.code)
            .join(Examination, Examination.id == TestSeries.examination_id))}
        self.exams = dict(db.execute(select(Examination.code, Examination.short_name)).all())
        self.attempts = attempts  # attempt id -> test title

    def exam(self, code: str) -> str:
        return self.exams.get(code, _words(code))

    def page(self, path: str) -> dict:
        """{label, kind, exam, pack, test} for a page address."""
        path = (path.split("?")[0].rstrip("/") or "/")[:300]
        out = {"label": PLAIN.get(path, path), "kind": "page", "exam": None, "pack": None, "test": None}
        parts = path.strip("/").split("/")
        if path in PLAIN:
            out["kind"] = "pack" if path == "/series" else "page"
        elif parts[:2] == ["student", "tests"] and len(parts) == 3:
            title, code = self.tests.get(parts[2], (_words(parts[2]), None))
            out.update(label=f"Opened test: {title}", kind="test_view", exam=code, test=title)
        elif parts[:2] == ["student", "test"] and len(parts) >= 3:
            title = self.attempts.get(parts[2], "a test")
            out.update(label=f"Writing test: {title}", kind="test_taking", test=title)
        elif parts[:2] == ["student", "results"] and len(parts) >= 3:
            out.update(label=f"Result: {self.attempts.get(parts[2], 'a test')}", kind="result")
        elif parts[0] == "series" and len(parts) == 2:
            title, code = self.packs.get(parts[1], (_words(parts[1]), None))
            out.update(label=f"Pack page: {title}", kind="pack", exam=code, pack=title)
        elif parts[0] in EXAM_SECTIONS and len(parts) >= 2 and re.fullmatch(r"[A-Z0-9_]+", parts[1]):
            code = parts[1]
            rest = parts[2:]
            detail = ""
            if "chapter" in rest and rest.index("chapter") + 1 < len(rest):
                detail = f"chapter tests: {_words(rest[rest.index('chapter') + 1])}"
            elif rest:
                detail = " · ".join(_words(r) for r in rest if r not in ("tests",)) or "tests"
            label = f"{EXAM_SECTIONS[parts[0]]} · {self.exam(code)}" + (f" · {detail}" if detail else "")
            out.update(label=label, kind="exam", exam=code)
        return out


def _sessions(times: list[datetime]) -> list[tuple[datetime, datetime, int]]:
    """(start, end, pages) per visit, oldest first."""
    out: list[list] = []
    for t in sorted(times):
        if out and t - out[-1][1] <= SESSION_GAP:
            out[-1][1] = t
            out[-1][2] += 1
        else:
            out.append([t, t, 1])
    return [(a, b, n) for a, b, n in out]


def _minutes(s: tuple[datetime, datetime, int]) -> float:
    return ((s[1] - s[0]) + LAST_PAGE).total_seconds() / 60


def journey(db: Session, user: UserRecord, now: datetime | None = None) -> dict:
    now = utc(now) or datetime.now(timezone.utc)
    uid = uuid.UUID(user.id)
    attempts = db.execute(select(Attempt, MockTest.title, MockTest.slug).join(MockTest, MockTest.id == Attempt.mock_test_id)
                          .where(Attempt.user_id == uid)).all()
    names = Names(db, {str(a.id): title for a, title, _ in attempts})

    own = db.scalars(select(PageView).where(PageView.user_id == uid)).all()
    browsers = {v.visitor_id for v in own}
    anon = db.scalars(select(PageView).where(PageView.visitor_id.in_(browsers), PageView.user_id.is_(None))).all() \
        if browsers else []
    views = sorted(own + list(anon), key=lambda v: utc(v.created_at))

    events: list[dict] = []
    exam_interest: Counter = Counter()
    packs_seen: Counter = Counter()
    tests_seen: Counter = Counter()
    chapters: Counter = Counter()
    for v in views:
        p = names.page(v.path)
        at = utc(v.created_at)
        events.append({"at": iso(at), "kind": p["kind"], "label": p["label"], "path": v.path,
                       "device": v.device, "from": v.referrer, "logged_in": v.user_id is not None})
        if p["exam"]:
            exam_interest[p["exam"]] += 1
        if p["pack"]:
            packs_seen[p["pack"]] += 1
        if p["kind"] == "test_view" and p["test"]:
            tests_seen[p["test"]] += 1
        if "chapter tests: " in p["label"]:
            chapters[p["label"].split("chapter tests: ")[1]] += 1

    started_titles = set()
    for a, title, _slug in attempts:
        started_titles.add(title)
        events.append({"at": iso(utc(a.started_at)), "kind": "test_start", "label": f"Started test: {title}"})
        if a.status in (AttemptStatus.SUBMITTED, AttemptStatus.AUTO_SUBMITTED) and a.submitted_at:
            score = (f"{round(float(a.score), 2):g} / {round(float(a.max_score), 2):g} ({float(a.score) / float(a.max_score) * 100:.0f}%)"
                     if a.score is not None and a.max_score else "")
            how = "Time ran out" if a.status == AttemptStatus.AUTO_SUBMITTED else "Submitted"
            events.append({"at": iso(utc(a.submitted_at)), "kind": "test_finish",
                           "label": f"{how}: {title}", "detail": score, "attempt": str(a.id)})
    for o in db.scalars(select(Order).where(Order.user_id == uid)):
        events.append({"at": iso(utc(o.created_at)), "kind": "checkout",
                       "label": f"Started to buy: {o.series_title or 'a pack'}", "detail": f"₹{o.amount_paise / 100:,.0f}"})
        if o.status == OrderStatus.PAID and o.paid_at:
            events.append({"at": iso(utc(o.paid_at)), "kind": "paid", "label": f"Paid for: {o.series_title or 'a pack'}",
                           "detail": f"₹{o.amount_paise / 100:,.0f}"})
    for e, title in db.execute(select(Entitlement, TestSeries.title).join(TestSeries, TestSeries.id == Entitlement.series_id)
                               .where(Entitlement.user_id == uid)):
        events.append({"at": iso(utc(e.valid_from)), "kind": "access", "label": f"Got access: {title}",
                       "detail": e.note or e.source.value.replace("_", " ")})
    for m in db.scalars(select(ContactMessage).where(ContactMessage.email == user.email.lower())):
        events.append({"at": iso(utc(m.created_at)), "kind": "message", "label": "Sent a message",
                       "detail": m.message[:300]})
    signed = parse_iso(user.created_at)
    if signed:
        events.append({"at": iso(signed), "kind": "signup", "label": "Signed up"})
    events.sort(key=lambda e: e["at"] or "", reverse=True)

    # Visits (sessions), time on site, when in the day, day by day.
    times = [utc(v.created_at) for v in views]
    sessions = _sessions(times)
    first_day = day(now) - timedelta(days=DAYS - 1)
    daily = {first_day + timedelta(days=i): {"pages": 0, "tests": 0, "minutes": 0.0} for i in range(DAYS)}
    for t in times:
        if (d := day(t)) in daily:
            daily[d]["pages"] += 1
    for s in sessions:
        if (d := day(s[0])) in daily:
            daily[d]["minutes"] += _minutes(s)
    for a, _, _ in attempts:
        if (d := day(utc(a.started_at))) in daily:
            daily[d]["tests"] += 1
    hours = Counter(t.astimezone(IST).hour for t in times)
    weekdays = Counter(t.astimezone(IST).weekday() for t in times)
    devices = Counter(v.device for v in views)
    sources = Counter(v.referrer or v.utm_source for v in views if v.referrer or v.utm_source)

    total_minutes = sum(_minutes(s) for s in sessions)
    not_started = [(t, n) for t, n in tests_seen.most_common() if t not in started_titles]
    hints = []
    if exam_interest:
        code = exam_interest.most_common(1)[0][0]
        hints.append(f"Most interested in {names.exam(code)} ({exam_interest[code]} pages)")
    if packs_seen:
        pack, n = packs_seen.most_common(1)[0]
        hints.append(f"Looked at the {pack} {n} time{'s' * (n != 1)}")
    if not_started:
        hints.append(f"Opened {len(not_started)} test{'s' * (len(not_started) != 1)} without starting "
                     f"{'them' if len(not_started) != 1 else 'it'}, e.g. {not_started[0][0]}")
    if chapters:
        hints.append("Chapters looked at: " + ", ".join(c for c, _ in chapters.most_common(3)))
    if hours:
        h = hours.most_common(1)[0][0]
        hints.append(f"Usually online around {h:02d}:00–{(h + 1) % 24:02d}:00 (a good time to message)")
    if sessions and now - sessions[-1][1] > timedelta(days=7):
        hints.append(f"Has not visited for {(now - sessions[-1][1]).days} days")

    return {
        "summary": {
            "visits": len(sessions), "pages": len(views), "pages_logged_out": len(anon),
            "minutes_total": round(total_minutes), "minutes_avg": round(total_minutes / len(sessions)) if sessions else 0,
            "pages_per_visit": round(len(views) / len(sessions), 1) if sessions else 0,
            "first_visit": iso(times[0]) if times else None, "last_visit": iso(times[-1]) if times else None,
            "first_source": next((v.referrer or v.utm_source for v in views if v.referrer or v.utm_source), None),
        },
        "visits": [{"start": iso(a), "end": iso(b), "pages": n, "minutes": round(_minutes((a, b, n)))}
                   for a, b, n in reversed(sessions)][:100],
        "daily": [{"date": d.isoformat(), "pages": v["pages"], "tests": v["tests"], "minutes": round(v["minutes"])}
                  for d, v in daily.items()],
        "hours": [hours.get(h, 0) for h in range(24)],
        "weekdays": [weekdays.get(w, 0) for w in range(7)],
        "devices": dict(devices), "sources": sources.most_common(5),
        "interests": {
            "exams": [(names.exam(c), n) for c, n in exam_interest.most_common(8)],
            "packs": packs_seen.most_common(8),
            "tests_opened_not_started": not_started[:10],
            "chapters": chapters.most_common(10),
        },
        "hints": hints,
        "events": events[:MAX_EVENTS],
        "events_total": len(events),
    }
