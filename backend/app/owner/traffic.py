"""Admin → Statistics: how many people visit, from where, what they open, and how many go on to sign up and take
a test. Counted from page views (no names, no contact details), with staff left out: admins, the owner, and any
browser that was ever used logged in as one of them.
"""
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.csv_store import UserRecord
from app.core import clock
from app.core.config import Settings
from app.models import Attempt
from app.models.enums import AttemptStatus
from app.models.visits import PageView
from app.owner.stats import IST, parse_iso, staff_ids

SECTIONS = [  # (label, path test), first match wins
    ("Home page", lambda p: p == "/"),
    ("Taking a test", lambda p: p.startswith("/student/test/")),
    ("Login / sign-up", lambda p: p.startswith(("/login", "/signup", "/forgot-password"))),
    ("Student dashboard", lambda p: p.startswith("/student")),
    ("Free tests", lambda p: p.startswith("/demo")),
    ("Daily quiz", lambda p: p.startswith("/daily-quiz")),
    ("Try 10 questions", lambda p: p.startswith("/try")),
    ("Question pages (PYQ)", lambda p: p.startswith("/pyq")),
    ("Mock tests", lambda p: p.startswith("/mock-tests") or "/tests" in p),
    ("Exam info", lambda p: p == "/exam-info"),
    ("Syllabus", lambda p: p.startswith("/syllabus") or p.endswith("/syllabus")),
    ("Exams", lambda p: p.startswith("/exams")),
    ("Previous-year papers", lambda p: p.startswith("/papers")),
    ("Test series / buying", lambda p: p.startswith("/series")),
    ("Notices, news, research", lambda p: p.startswith(("/notices", "/current-affairs", "/research"))),
    ("Guides and help", lambda p: p.startswith(("/guides", "/help", "/about", "/sample-result"))),
]
EXAM_IN_PATH = re.compile(r"^/(?:exams|mock-tests|syllabus|papers|try|pyq|guides)/([A-Z0-9_]{2,40})")
EXAM_NAMES = {"GATE_AG": "GATE AG", "ICAR_PG": "ICAR PG", "ICAR_T3_T4": "ICAR T-3/T-4", "CWC_MT_TECH": "CWC AM",
              "BPSC_AE": "BPSC AE", "RPSC_AE": "RPSC AAE", "UPPSC_AE": "UPPSC AE",
              "UPSSSC_JE_AG": "UPSSSC JE", "MPESB_G3_AE": "MPESB Sub Engineer", "NSC_DT_AE": "NSC Diploma Trainee",
              "OICL_AO_AG": "OICL AO",
              "ICAR_TA_AGRI": "ICAR T-3/T-4", "ICAR_TA_AE": "ICAR T-3/T-4"}  # (old codes of T-3/T-4)
SITES = [  # referrer site -> source name
    (re.compile(r"(^|\.)google\."), "Google"), (re.compile(r"(^|\.)bing\.|duckduckgo|yahoo"), "Other search engines"),
    (re.compile(r"t\.me|telegram"), "Telegram"), (re.compile(r"whatsapp|wa\.me"), "WhatsApp"),
    (re.compile(r"facebook|fb\.|instagram"), "Facebook / Instagram"), (re.compile(r"youtube|youtu\.be"), "YouTube"),
]
CAMPAIGNS = {"promo": "Exam posters", "dailymock": "Daily GATE mock poster", "allexams": "4-exams poster",
             "quiz": "Daily quiz post", "pinned": "Pinned list", "toppers": "Top scorers post",
             "notice": "Exam notices", "mock": "New mock posts"}


def section(path: str) -> str:
    return next((label for label, test in SECTIONS if test(path)), "Other pages")


def source(v: PageView) -> str:
    if v.utm_source:
        return v.utm_source.split(":")[0].strip().capitalize() or "Direct"
    for pattern, name in SITES:
        if v.referrer and pattern.search(v.referrer):
            return name
    return v.referrer or "Direct / shared link"


def traffic(db: Session, users: list[UserRecord], settings: Settings, days: int) -> dict:
    now = clock.now()
    today = now.astimezone(IST).date()
    start_day = today - timedelta(days=days - 1)
    start = datetime.combine(start_day, datetime.min.time(), tzinfo=IST)
    prev_start = start - timedelta(days=days)
    staff = staff_ids(users, settings)

    views = list(db.scalars(select(PageView).where(PageView.created_at >= prev_start).order_by(PageView.created_at)))
    staff_browsers = {v.visitor_id for v in views if v.user_id and str(v.user_id) in staff}
    views = [v for v in views if v.visitor_id not in staff_browsers]
    at = lambda v: clock.aware(v.created_at)  # noqa: E731
    cur = [v for v in views if at(v) >= start]
    prev = [v for v in views if at(v) < start]
    seen_before = {v.visitor_id for v in db.scalars(select(PageView).where(PageView.created_at < start))}

    def day_of(v):
        return at(v).astimezone(IST).date()

    days_list = [start_day + timedelta(days=i) for i in range(days)]
    daily = {d: {"visitors": set(), "page_views": 0, "new_visitors": set(), "logged_in": set(), "signups": 0,
                 "tests": 0} for d in days_list}
    first_seen: dict[str, datetime] = {}
    cur = [v for v in cur if day_of(v) in daily]  # (a view stamped after "now" by another clock is left out)
    for v in cur:
        d = daily[day_of(v)]
        d["visitors"].add(v.visitor_id)
        d["page_views"] += 1
        if v.user_id:
            d["logged_in"].add(str(v.user_id))
        first_seen.setdefault(v.visitor_id, at(v))
    for vid, t in first_seen.items():
        if vid not in seen_before:
            daily[t.astimezone(IST).date()]["new_visitors"].add(vid)

    customers = [u for u in users if u.id not in staff]
    signups = [u for u in customers if (c := parse_iso(u.created_at)) and c >= start]
    for u in signups:
        d = parse_iso(u.created_at).astimezone(IST).date()
        if d in daily:
            daily[d]["signups"] += 1
    attempts = [a for a in db.scalars(select(Attempt).where(Attempt.started_at >= start)) if str(a.user_id) not in staff]
    for a in attempts:
        d = clock.aware(a.started_at).astimezone(IST).date()
        if d in daily:
            daily[d]["tests"] += 1
    finished = [a for a in attempts if a.status != AttemptStatus.IN_PROGRESS]

    visitors = {v.visitor_id for v in cur}
    prev_visitors = {v.visitor_id for v in prev}
    new = {vid for vid in visitors if vid not in seen_before}
    logged_in = {str(v.user_id) for v in cur if v.user_id}
    online = {v.visitor_id for v in cur if at(v) >= now - timedelta(minutes=5)}

    def ranked(counter: Counter, limit=12):
        return [{"label": k, "value": n} for k, n in counter.most_common(limit)]

    def distinct_by(key) -> Counter:
        groups = defaultdict(set)
        for v in cur:
            k = key(v)
            if k:
                groups[k].add(v.visitor_id)
        return Counter({k: len(s) for k, s in groups.items()})

    # each visitor's first page in the period, and where they came from on their first visit
    landing, came_from = {}, {}
    for v in cur:
        landing.setdefault(v.visitor_id, v.path)
        if v.visitor_id not in came_from or (came_from[v.visitor_id] == "Direct / shared link" and (v.utm_source or v.referrer)):
            came_from[v.visitor_id] = source(v)
    page_views = Counter(v.path for v in cur)
    page_visitors = distinct_by(lambda v: v.path)
    hours = [0] * 24
    for vid, h in {(v.visitor_id, at(v).astimezone(IST).hour) for v in cur}:
        hours[h] += 1
    weekdays = [0] * 7
    for vid, w in {(v.visitor_id, day_of(v)) for v in cur}:
        weekdays[w.weekday()] += 1
    saw_login = {v.visitor_id for v in cur if section(v.path) == "Login / sign-up"}
    tested_users = {str(a.user_id) for a in attempts}
    finished_users = {str(a.user_id) for a in finished}

    return {
        "days": days,
        "kpis": {
            "visitors": len(visitors), "prev_visitors": len(prev_visitors),
            "page_views": len(cur), "prev_page_views": len(prev),
            "new_visitors": len(new), "returning_visitors": len(visitors - new),
            "logged_in": len(logged_in), "signups": len(signups),
            "tests_started": len(attempts), "tests_finished": len(finished),
            "pages_per_visitor": round(len(cur) / len(visitors), 1) if visitors else 0,
            "online_now": len(online), "accounts": len(customers),
        },
        "daily": [{"date": d.isoformat(), "visitors": len(x["visitors"]), "page_views": x["page_views"],
                   "new_visitors": len(x["new_visitors"]), "logged_in": len(x["logged_in"]), "signups": x["signups"],
                   "tests": x["tests"]} for d, x in daily.items()],
        "hours": hours,
        "weekdays": weekdays,
        "funnel": [{"label": "Visited the site", "value": len(visitors)},
                   {"label": "Opened login or sign-up", "value": len(saw_login)},
                   {"label": "Signed up", "value": len(signups)},
                   {"label": "Started a test", "value": len(tested_users)},
                   {"label": "Finished a test", "value": len(finished_users)}],
        "sources": ranked(Counter(came_from.values())),
        "campaigns": ranked(distinct_by(lambda v: CAMPAIGNS.get(v.utm_source.split(":", 1)[1], v.utm_source.split(":", 1)[1])
                                         if v.utm_source and ":" in v.utm_source else None)),
        "sections": ranked(distinct_by(lambda v: section(v.path)), 20),
        "exams": ranked(distinct_by(lambda v: EXAM_NAMES.get(m.group(1), m.group(1)) if (m := EXAM_IN_PATH.match(v.path)) else None)),
        "top_pages": [{"label": p, "value": n, "visitors": page_visitors[p]} for p, n in page_views.most_common(15)],
        "landing": ranked(Counter(landing.values()), 10),
        "devices": ranked(distinct_by(lambda v: {"phone": "Phone", "tablet": "Tablet"}.get(v.device, "Computer"))),
        "countries": ranked(distinct_by(lambda v: v.country or "Unknown")),
    }
