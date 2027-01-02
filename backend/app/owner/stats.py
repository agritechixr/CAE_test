"""Numbers for the owner's Overview and People pages: visitors, sign-ups, sales, tests and who to follow up.

Staff (admins and the on-screen-code testing accounts) are left out everywhere, so the owner's own clicks
and test runs do not count as customers. Days are Indian days (Asia/Kolkata).
"""
import uuid
from collections import Counter, defaultdict, namedtuple
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.csv_store import UserRecord
from app.core.config import Settings
from app.models import Attempt, ContactMessage, Entitlement, MockTest, Order, PageView, QuestionReport, TestSeries
from app.models.enums import AttemptStatus, OrderStatus, ReportStatus

IST = ZoneInfo("Asia/Kolkata")
ONLINE_MINUTES = 5
DONE = (AttemptStatus.SUBMITTED, AttemptStatus.AUTO_SUBMITTED)
INTEREST_PATHS = ("/series", "/mock-tests")  # pages about the paid packs


def utc(dt: datetime | None) -> datetime | None:
    """Aware UTC. Naive values come from SQLite in tests, where now() is UTC."""
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def parse_iso(s: str) -> datetime | None:
    try:
        return utc(datetime.fromisoformat(s)) if s else None
    except ValueError:
        return None


def day(dt: datetime) -> date:
    return dt.astimezone(IST).date()


def iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt else None


def staff_ids(users: list[UserRecord], settings: Settings) -> set[str]:
    testers = {x.strip().lower() for x in settings.otp_show_code_only_for.split(",") if x.strip()}
    digits = lambda s: "".join(ch for ch in s if ch.isdigit())[-10:]
    tester_phones = {digits(t) for t in testers if digits(t)}
    return {u.id for u in users
            if u.role == "admin" or settings.is_owner(u.email) or u.email.lower() in testers
            or (digits(u.phone) and digits(u.phone) in tester_phones)}


def _uid(v) -> str | None:
    return str(v) if v is not None else None


View = namedtuple("View", "visitor_id user_id path referrer utm_source device country created_at")


@dataclass
class Person:
    user: UserRecord
    page_views: int = 0
    pack_page_views: int = 0
    last_seen: datetime | None = None
    attempts: int = 0
    finished: int = 0
    best_pct: float | None = None
    avg_pct: float | None = None
    last_test: datetime | None = None
    paid_orders: int = 0
    spent_paise: int = 0
    packs: list[str] = field(default_factory=list)
    unpaid_checkouts: list[str] = field(default_factory=list)  # packs they started to buy but did not pay for
    last_checkout: datetime | None = None

    @property
    def last_active(self) -> datetime | None:
        times = [t for t in (self.last_seen, self.last_test, parse_iso(self.user.last_login_at), self.last_checkout) if t]
        return max(times) if times else None

    def lead(self, now: datetime) -> tuple[int, list[str]]:
        """How promising for an offer (0 for buyers), and why."""
        if self.paid_orders:
            return 0, []
        score, why = 0, []
        if self.unpaid_checkouts:
            score += 50
            why.append(f"Started to buy {', '.join(sorted(set(self.unpaid_checkouts)))} but did not pay")
        if self.finished:
            score += min(40, 8 * self.finished)
            why.append(f"Finished {self.finished} test{'s' * (self.finished != 1)}")
        if self.pack_page_views:
            score += min(20, 2 * self.pack_page_views)
            why.append(f"Looked at the packs {self.pack_page_views} time{'s' * (self.pack_page_views != 1)}")
        active = self.last_active
        if active and now - active <= timedelta(days=7):
            score += 20
            why.append("Active this week")
        if self.best_pct is not None and self.best_pct >= 60:
            score += 5
            why.append(f"Scores well ({self.best_pct:.0f}%)")
        return score, why

    def tags(self, now: datetime) -> list[str]:
        t = []
        signed = parse_iso(self.user.created_at)
        if self.paid_orders:
            t.append("Customer")
        if self.unpaid_checkouts and not self.paid_orders:
            t.append("Checkout not finished")
        if signed and now - signed <= timedelta(days=7):
            t.append("New")
        if not self.user.email_verified_at:
            t.append("Email not confirmed")
        active = self.last_active
        quiet_since = active or signed  # never came back after signing up: count from the sign-up
        if active and now - active <= timedelta(days=7):
            t.append("Active")
        elif not quiet_since or now - quiet_since > timedelta(days=30):
            t.append("Inactive 30+ days")
        if not self.attempts:
            t.append("No test yet")
        return t

    def out(self, now: datetime) -> dict:
        score, why = self.lead(now)
        u = self.user
        return {
            "id": u.id, "name": u.name, "email": u.email, "phone": u.phone, "is_active": u.is_active,
            "primary_exam": u.primary_exam or None, "exams": u.exam_code_list, "preparing": u.preparing or None,
            "signed_up": iso(parse_iso(u.created_at)), "last_login": iso(parse_iso(u.last_login_at)),
            "last_seen": iso(self.last_seen), "last_active": iso(self.last_active),
            "page_views": self.page_views, "tests_started": self.attempts, "tests_finished": self.finished,
            "best_pct": self.best_pct, "avg_pct": self.avg_pct, "paid_orders": self.paid_orders,
            "spent_paise": self.spent_paise, "packs": sorted(set(self.packs)),
            "unpaid_checkouts": sorted(set(self.unpaid_checkouts)),
            "lead_score": score, "lead_reasons": why, "tags": self.tags(now),
        }


def last_visits(db: Session) -> dict[str, datetime]:
    """When each account last used the site: opened a page, worked on a test or started a purchase.

    A login lasts for weeks, so the last login alone is much older than the last visit.
    """
    last: dict[str, datetime] = {}
    for query in (
        select(PageView.user_id, func.max(PageView.created_at)).where(PageView.user_id.is_not(None)).group_by(PageView.user_id),
        select(Attempt.user_id, func.max(func.coalesce(Attempt.last_activity_at, Attempt.started_at))).group_by(Attempt.user_id),
        # A test handed in by the clock (auto-submitted) is not a visit.
        select(Attempt.user_id, func.max(Attempt.submitted_at)).where(Attempt.status == AttemptStatus.SUBMITTED)
        .group_by(Attempt.user_id),
        select(Order.user_id, func.max(Order.created_at)).group_by(Order.user_id),
    ):
        for uid, t in db.execute(query):
            if uid is not None and t is not None:
                last[_uid(uid)] = max(filter(None, (last.get(_uid(uid)), utc(t))))
    return last


def last_seen(user: UserRecord, visits: dict[str, datetime]) -> datetime | None:
    """The last visit or the last login, whichever is later."""
    return max(filter(None, (visits.get(user.id), parse_iso(user.last_login_at))), default=None)


def people(db: Session, users: list[UserRecord], settings: Settings, include: str | None = None) -> dict[str, Person]:
    """Everyone but staff; `include` keeps that one account even if it is staff (its own page)."""
    staff = staff_ids(users, settings) - {include}
    by_id = {u.id: Person(u) for u in users if u.id not in staff}

    visits = last_visits(db)
    for p in by_id.values():
        p.last_seen = last_seen(p.user, visits)
    for uid, n in db.execute(select(PageView.user_id, func.count())
                             .where(PageView.user_id.is_not(None)).group_by(PageView.user_id)):
        if (p := by_id.get(_uid(uid))):
            p.page_views = n
    interest = PageView.path.like(f"{INTEREST_PATHS[0]}%") | PageView.path.like(f"{INTEREST_PATHS[1]}%")
    for uid, n in db.execute(select(PageView.user_id, func.count()).where(PageView.user_id.is_not(None), interest)
                             .group_by(PageView.user_id)):
        if (p := by_id.get(_uid(uid))):
            p.pack_page_views = n

    pcts: dict[str, list[float]] = defaultdict(list)
    for uid, status, score, max_score, started in db.execute(
            select(Attempt.user_id, Attempt.status, Attempt.score, Attempt.max_score, Attempt.started_at)):
        p = by_id.get(_uid(uid))
        if not p:
            continue
        p.attempts += 1
        started = utc(started)
        p.last_test = max(filter(None, (p.last_test, started)), default=None)
        if status in DONE:
            p.finished += 1
            if score is not None and max_score:
                pcts[p.user.id].append(float(score) / float(max_score) * 100)
    for uid, values in pcts.items():
        by_id[uid].best_pct = round(max(values), 1)
        by_id[uid].avg_pct = round(sum(values) / len(values), 1)

    paid_series: dict[str, set[int]] = defaultdict(set)
    orders = db.execute(select(Order.user_id, Order.status, Order.amount_paise, Order.series_id, Order.series_title,
                               Order.created_at).order_by(Order.created_at)).all()
    for uid, status, amount, series_id, title, created in orders:
        if (p := by_id.get(_uid(uid))) and status == OrderStatus.PAID:
            p.paid_orders += 1
            p.spent_paise += amount
            p.packs.append(title or "Pack")
            paid_series[p.user.id].add(series_id)
    for uid, status, amount, series_id, title, created in orders:
        p = by_id.get(_uid(uid))
        if not p:
            continue
        p.last_checkout = max(filter(None, (p.last_checkout, utc(created))), default=None)
        if status in (OrderStatus.CREATED, OrderStatus.FAILED) and series_id not in paid_series[p.user.id]:
            p.unpaid_checkouts.append(title or "a pack")
    return by_id


def overview(db: Session, users: list[UserRecord], settings: Settings, days: int,
             now: datetime | None = None) -> dict:
    now = utc(now) or datetime.now(timezone.utc)
    today = day(now)
    first_day = today - timedelta(days=days - 1)
    start = datetime.combine(first_day, datetime.min.time(), IST).astimezone(timezone.utc)
    staff = staff_ids(users, settings)
    names = {u.id: u.name for u in users}
    customers = [u for u in users if u.id not in staff]

    def bucket():
        return {d: 0 for d in (first_day + timedelta(days=i) for i in range(days))}

    # Visitors
    views = [v for v in db.execute(select(PageView.visitor_id, PageView.user_id, PageView.path, PageView.referrer,
                                          PageView.utm_source, PageView.device, PageView.country, PageView.created_at)
                                   .where(PageView.created_at >= start - timedelta(days=1)))
             if _uid(v.user_id) not in staff]
    views = [View(*v[:-1], utc(v.created_at)) for v in views]
    views = [v for v in views if v.created_at >= start]
    daily_visitors: dict[date, set] = defaultdict(set)
    daily_views = bucket()
    first_seen: dict[str, datetime] = {}
    for v in views:
        d = day(v.created_at)
        daily_visitors[d].add(v.visitor_id)
        daily_views[d] = daily_views.get(d, 0) + 1
    # A visitor is "new" in this period if their first view ever falls in it.
    ids = {v.visitor_id for v in views}
    returning = set()
    if ids:
        for vid, first in db.execute(select(PageView.visitor_id, func.min(PageView.created_at))
                                     .where(PageView.visitor_id.in_(ids)).group_by(PageView.visitor_id)):
            first_seen[vid] = utc(first)
            if utc(first) < start:
                returning.add(vid)
    visitor_device = {v.visitor_id: v.device for v in views}
    visitor_country = {v.visitor_id: v.country for v in views if v.country}
    sources = Counter()
    for vid in ids:
        first_ref = next((v for v in views if v.visitor_id == vid), None)
        src = ((first_ref.utm_source or "").split(":")[0] or first_ref.referrer) if first_ref else None
        sources[src or "Direct / typed"] += 1
    pages = Counter(v.path for v in views)

    online_since = now - timedelta(minutes=ONLINE_MINUTES)
    latest: dict[str, tuple] = {}
    for v in views:
        if v.created_at >= online_since and (v.visitor_id not in latest or v.created_at > latest[v.visitor_id][0]):
            latest[v.visitor_id] = (v.created_at, v)
    online = [{"name": names.get(_uid(v.user_id)) if v.user_id else None, "user_id": _uid(v.user_id),
               "path": v.path, "device": v.device, "country": v.country, "at": iso(t)}
              for t, v in sorted(latest.values(), key=lambda x: x[0], reverse=True)]

    # Sign-ups and logins (users.csv)
    daily_signups = bucket()
    signups_period: list[UserRecord] = []
    logins_today = 0
    for u in customers:
        created = parse_iso(u.created_at)
        if created and created >= start:
            signups_period.append(u)
            daily_signups[day(created)] = daily_signups.get(day(created), 0) + 1
        login = parse_iso(u.last_login_at)
        if login and day(login) == today:
            logins_today += 1

    # Sales
    orders = [o for o in db.scalars(select(Order).order_by(Order.created_at.desc())) if str(o.user_id) not in staff]
    paid = [o for o in orders if o.status == OrderStatus.PAID]
    daily_sales, daily_revenue = bucket(), bucket()
    for o in paid:
        t = utc(o.paid_at or o.created_at)
        if t >= start:
            daily_sales[day(t)] = daily_sales.get(day(t), 0) + 1
            daily_revenue[day(t)] = daily_revenue.get(day(t), 0) + o.amount_paise
    buyers = {str(o.user_id) for o in paid}
    by_pack: dict[str, dict] = {}
    for o in paid:
        row = by_pack.setdefault(o.series_title or "Pack", {"pack": o.series_title or "Pack", "orders": 0, "revenue_paise": 0})
        row["orders"] += 1
        row["revenue_paise"] += o.amount_paise
    recent_orders = [{
        "at": iso(utc(o.paid_at or o.created_at)), "user_id": str(o.user_id), "name": names.get(str(o.user_id)),
        "pack": o.series_title, "amount_paise": o.amount_paise, "discount_paise": o.discount_paise,
        "status": o.status.value, "provider": o.provider, "failure_reason": o.failure_reason,
    } for o in orders[:25]]

    # Tests
    attempts = [a for a in db.execute(select(Attempt.user_id, Attempt.status, Attempt.started_at, Attempt.submitted_at,
                                             Attempt.mock_test_id, Attempt.score, Attempt.max_score)
                                      .where(Attempt.started_at >= start - timedelta(days=1)))
                if str(a.user_id) not in staff and utc(a.started_at) >= start]
    daily_tests = bucket()
    test_counts = Counter()
    for a in attempts:
        daily_tests[day(utc(a.started_at))] = daily_tests.get(day(utc(a.started_at)), 0) + 1
        test_counts[a.mock_test_id] += 1
    titles = dict(db.execute(select(MockTest.id, MockTest.title).where(MockTest.id.in_(set(test_counts)))).all()) if test_counts else {}
    all_attempt_users = {str(u) for u in db.scalars(select(Attempt.user_id).distinct())}
    checkout_users = {str(o.user_id) for o in orders}

    # Funnel for people who signed up in the period
    signup_ids = {u.id for u in signups_period}
    funnel = {
        "visitors": len(ids),
        "signed_up": len(signup_ids),
        "took_a_test": len(signup_ids & all_attempt_users),
        "started_checkout": len(signup_ids & checkout_users),
        "paid": len(signup_ids & buyers),
    }

    # Activity feed
    events = []
    for u in customers:
        if (t := parse_iso(u.created_at)) and t >= start:
            events.append((t, "signup", u.id, f"{u.name} signed up" + (f" for {u.primary_exam}" if u.primary_exam else "")))
        if (t := parse_iso(u.last_login_at)) and t >= start:
            events.append((t, "login", u.id, f"{u.name} logged in"))
    for o in orders:
        t = utc(o.paid_at or o.created_at)
        if t < start:
            continue
        who = names.get(str(o.user_id), "Someone")
        if o.status == OrderStatus.PAID:
            events.append((t, "purchase", str(o.user_id), f"{who} bought {o.series_title} for ₹{o.amount_paise / 100:,.0f}"))
        elif o.status in (OrderStatus.CREATED, OrderStatus.FAILED):
            events.append((t, "checkout", str(o.user_id), f"{who} started to buy {o.series_title} (not paid)"))
    for a in attempts:
        if a.status in DONE and a.submitted_at:
            pct = f" · {float(a.score) / float(a.max_score) * 100:.0f}%" if a.score is not None and a.max_score else ""
            events.append((utc(a.submitted_at), "test", str(a.user_id),
                           f"{names.get(str(a.user_id), 'Someone')} finished {titles.get(a.mock_test_id, 'a test')}{pct}"))
    for m in db.scalars(select(ContactMessage).where(ContactMessage.created_at >= start)):
        events.append((utc(m.created_at), "message", None, f"Message from {m.name}: {m.message[:80]}"))
    events.sort(key=lambda e: e[0], reverse=True)

    # Leads
    everyone = people(db, users, settings)
    leads = sorted((p.out(now) for p in everyone.values()), key=lambda r: (-r["lead_score"], r["last_active"] or ""))
    leads = [r for r in leads if r["lead_score"] > 0][:15]

    exams = Counter(u.primary_exam or "Not chosen" for u in customers)
    revenue_total = sum(o.amount_paise for o in paid)
    series = lambda b: [b.get(first_day + timedelta(days=i), 0) for i in range(days)]
    return {
        "generated_at": iso(now), "days": days,
        "kpis": {
            "online_now": len(online),
            "visitors_today": len(daily_visitors.get(today, set())),
            "visitors_period": len(ids), "new_visitors_period": len(ids - returning),
            "page_views_period": len(views),
            "students_total": len(customers),
            "signups_today": daily_signups.get(today, 0), "signups_period": len(signups_period),
            "logins_today": logins_today,
            "customers_total": len(buyers),
            "orders_period": sum(series(daily_sales)), "revenue_period_paise": sum(series(daily_revenue)),
            "revenue_total_paise": revenue_total,
            "tests_period": len(attempts),
            "tests_finished_period": sum(1 for a in attempts if a.status in DONE),
            "unpaid_checkouts": sum(1 for p in everyone.values() if p.unpaid_checkouts and not p.paid_orders),
            "open_messages": db.scalar(select(func.count()).where(ContactMessage.handled.is_(False))) or 0,
            "open_reports": db.scalar(select(func.count()).where(QuestionReport.status == ReportStatus.OPEN)) or 0,
            "active_packs": sum(1 for u, until in db.execute(select(Entitlement.user_id, Entitlement.valid_until))
                                if str(u) not in staff and utc(until) >= now),
        },
        "daily": [{"date": (first_day + timedelta(days=i)).isoformat(),
                   "visitors": len(daily_visitors.get(first_day + timedelta(days=i), set())),
                   "page_views": series(daily_views)[i], "signups": series(daily_signups)[i],
                   "orders": series(daily_sales)[i], "revenue_paise": series(daily_revenue)[i],
                   "tests": series(daily_tests)[i]} for i in range(days)],
        "funnel": funnel,
        "sales_by_pack": sorted(by_pack.values(), key=lambda r: -r["revenue_paise"]),
        "recent_orders": recent_orders,
        "top_tests": [{"title": titles.get(k, "Test"), "attempts": n} for k, n in test_counts.most_common(8)],
        "top_pages": [{"path": k, "views": n} for k, n in pages.most_common(10)],
        "sources": [{"source": k, "visitors": n} for k, n in sources.most_common(8)],
        "devices": [{"device": k, "visitors": n} for k, n in Counter(visitor_device.values()).most_common()],
        "countries": [{"country": k, "visitors": n} for k, n in Counter(visitor_country.values()).most_common(8)],
        "exams": [{"exam": k, "students": n} for k, n in exams.most_common()],
        "online": online,
        "activity": [{"at": iso(t), "kind": k, "user_id": uid, "text": text} for t, k, uid, text in events[:40]],
        "leads": leads,
    }


def person_detail(db: Session, user: UserRecord, base: Person | None, now: datetime) -> dict:
    uid = uuid.UUID(user.id)
    orders = db.scalars(select(Order).where(Order.user_id == uid).order_by(Order.created_at.desc())).all()
    ents = db.execute(select(Entitlement, TestSeries.title).join(TestSeries, TestSeries.id == Entitlement.series_id)
                      .where(Entitlement.user_id == uid).order_by(Entitlement.valid_until.desc())).all()
    attempts = db.execute(select(Attempt, MockTest.title).join(MockTest, MockTest.id == Attempt.mock_test_id)
                          .where(Attempt.user_id == uid).order_by(Attempt.started_at.desc()).limit(100)).all()
    views = db.scalars(select(PageView).where(PageView.user_id == uid)
                       .order_by(PageView.created_at.desc()).limit(200)).all()
    messages = db.scalars(select(ContactMessage).where(ContactMessage.email == user.email.lower())
                          .order_by(ContactMessage.created_at.desc())).all()
    reports = db.scalar(select(func.count()).where(QuestionReport.user_id == uid)) or 0
    summary = (base or Person(user)).out(now)
    return {
        **summary,
        "email_verified": bool(user.email_verified_at), "phone_verified": bool(user.phone_verified_at),
        "orders": [{"at": iso(utc(o.created_at)), "paid_at": iso(utc(o.paid_at)), "pack": o.series_title,
                    "amount_paise": o.amount_paise, "discount_paise": o.discount_paise, "status": o.status.value,
                    "provider": o.provider, "failure_reason": o.failure_reason} for o in orders],
        "packs_access": [{"pack": title, "source": e.source.value, "valid_until": iso(utc(e.valid_until)),
                          "active": utc(e.valid_until) >= now} for e, title in ents],
        "attempts": [{"id": str(a.id), "test": title, "status": a.status.value, "started_at": iso(utc(a.started_at)),
                      "submitted_at": iso(utc(a.submitted_at)),
                      "score": float(a.score) if a.score is not None else None,
                      "max_score": float(a.max_score) if a.max_score is not None else None,
                      "correct": a.correct_count, "incorrect": a.incorrect_count} for a, title in attempts],
        "visits": [{"at": iso(utc(v.created_at)), "path": v.path, "device": v.device, "referrer": v.referrer}
                   for v in views],
        "messages": [{"at": iso(utc(m.created_at)), "message": m.message, "handled": m.handled} for m in messages],
        "question_reports": reports,
    }
