"""The owner's tracking pages: who may open them, visitor counting, and the numbers they show."""
import time
import uuid

from app.models import Examination, Order, PageView, TestSeries
from app.models.enums import OrderStatus
from tests.conftest import ALICE
from tests.test_student_portal import make_admin, signup_and_login

OWNER = {"name": "Site Owner", "email": "owner@example.com", "phone": "+91 91234 56780", "password": "secret123"}
BOB = {"name": "Bob Singh", "email": "bob@example.com", "phone": "+91 98765 00001", "password": "secret123"}
UA_PHONE = {"user-agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) Mobile/15E148"}


def login_owner(env, identifier=None):
    """Owner's code is never shown on screen: take it from what was 'emailed'."""
    c = env["client"]
    c.post("/api/v1/auth/logout")
    ident = identifier or OWNER["email"]
    r = c.post("/api/v1/auth/otp/request", json={"identifier": ident})
    assert r.status_code == 200 and r.json()["dev_otp"] is None
    code = env["sender"].sent[-1][2]
    env["clock"].now += 61
    assert c.post("/api/v1/auth/otp/verify", json={"identifier": ident, "otp": code}).status_code == 200


def setup(env):
    env["settings"].owner_emails = "owner@example.com"
    c = env["client"]
    assert c.post("/api/v1/auth/signup", json=OWNER).status_code == 201
    make_admin(env, "owner@example.com")
    signup_and_login(env, ALICE)  # an ordinary admin
    make_admin(env, "asha@example.com")
    return c


def test_only_the_owner_logged_in_by_email_code_opens_the_pages(env):
    c = setup(env)
    r = c.get("/api/v1/admin/owner/overview")
    assert r.status_code == 403 and "owner" in r.json()["detail"]  # another admin
    login_owner(env, OWNER["phone"])  # mobile number: not enough
    assert c.get("/api/v1/admin/owner/overview").status_code == 403
    login_owner(env)
    assert c.get("/api/v1/admin/owner/overview").status_code == 200
    assert c.get("/api/v1/admin/owner/people").status_code == 200
    assert "owner.login" in env["audit"].path.read_text()

    real = time.time
    time.time = lambda: real() + 13 * 3600  # the owner session lasts 12 hours
    try:
        assert c.get("/api/v1/admin/owner/overview").status_code == 403
    finally:
        time.time = real
    c.post("/api/v1/auth/logout")
    assert c.get("/api/v1/admin/owner/overview").status_code == 401


def test_tracking_skips_bots_and_admin_pages(env, db):
    c = env["client"]
    body = {"visitor_id": "v-1234567890", "path": "/exams?x=1", "referrer": "https://www.google.com/search?q=gate"}
    assert c.post("/api/v1/track", json=body, headers=UA_PHONE).status_code == 204
    c.post("/api/v1/track", json={**body, "path": "/admin/users"}, headers=UA_PHONE)
    c.post("/api/v1/track", json=body, headers={"user-agent": "Googlebot/2.1"})
    assert c.post("/api/v1/track", json={**body, "visitor_id": "bad id!"}, headers=UA_PHONE).status_code == 422
    rows = db.query(PageView).all()
    assert len(rows) == 1
    assert (rows[0].path, rows[0].referrer, rows[0].device, rows[0].user_id) == ("/exams", "google.com", "phone", None)


def test_overview_counts_visitors_signups_sales_and_finds_leads(env, db):
    c = setup(env)
    c.post("/api/v1/auth/logout")
    bob = signup_and_login(env, BOB)
    for path in ("/", "/series/gate", "/series/gate"):
        c.post("/api/v1/track", json={"visitor_id": "bob-visitor-1", "path": path}, headers=UA_PHONE)
    c.post("/api/v1/auth/logout")
    c.post("/api/v1/track", json={"visitor_id": "anon-visitor-2", "path": "/"}, headers=UA_PHONE)
    exam = db.query(Examination).first()
    pack = TestSeries(slug="gate-pack", title="GATE pack", examination_id=exam.id, price_paise=49900, validity_days=365)
    db.add(pack)
    db.flush()
    db.add(Order(user_id=uuid.UUID(bob["id"]), series_id=pack.id, list_price_paise=49900, amount_paise=49900,
                 status=OrderStatus.CREATED, idempotency_key="k1", series_title="GATE pack", provider="fake"))
    db.commit()

    login_owner(env)
    c.post("/api/v1/track", json={"visitor_id": "owner-visitor", "path": "/"}, headers=UA_PHONE)  # not counted
    o = c.get("/api/v1/admin/owner/overview?days=7").json()
    k = o["kpis"]
    assert k["visitors_period"] == 2 and k["page_views_period"] == 4
    assert k["signups_period"] == 1 and k["students_total"] == 1  # staff are not students
    assert k["unpaid_checkouts"] == 1 and k["revenue_total_paise"] == 0
    assert o["funnel"] == {"visitors": 2, "signed_up": 1, "took_a_test": 0, "started_checkout": 1, "paid": 0}
    assert o["leads"][0]["email"] == "bob@example.com"
    assert any("did not pay" in r for r in o["leads"][0]["lead_reasons"])
    assert {p["path"] for p in o["top_pages"]} == {"/", "/series/gate"}
    assert len(o["daily"]) == 7 and o["daily"][-1]["visitors"] == 2

    p = c.get("/api/v1/admin/owner/people?show=checkout").json()
    assert p["total"] == 1 and p["items"][0]["unpaid_checkouts"] == ["GATE pack"]
    d = c.get(f"/api/v1/admin/owner/people/{bob['id']}").json()
    assert d["orders"][0]["status"] == "created" and len(d["visits"]) == 3
    j = d["journey"]  # the same, readable: one visit, named pages, the checkout, and what to offer
    assert j["summary"]["visits"] == 1 and j["summary"]["pages"] == 3 and j["summary"]["pages_logged_out"] == 0
    labels = [e["label"] for e in j["events"]]
    assert "Home page" in labels and labels.count("Pack page: gate") == 2
    assert "Started to buy: GATE pack" in labels and "Signed up" in labels
    assert j["interests"]["packs"] == [["gate", 2]] and any("gate 2 times" in h for h in j["hints"])
    assert len(j["daily"]) == 30 and j["daily"][-1]["pages"] == 3 and sum(j["hours"]) == 3
    csv_text = c.get("/api/v1/admin/owner/people.csv?show=leads").text
    assert "bob@example.com" in csv_text and "asha@example.com" not in csv_text

    # Once Bob pays he is a customer, not a lead.
    order = db.query(Order).one()
    order.status, order.paid_at = OrderStatus.PAID, order.created_at
    db.commit()
    o = c.get("/api/v1/admin/owner/overview?days=7").json()
    assert o["kpis"]["revenue_total_paise"] == 49900 and o["kpis"]["customers_total"] == 1
    assert o["kpis"]["unpaid_checkouts"] == 0 and o["leads"] == []
    assert o["sales_by_pack"] == [{"pack": "GATE pack", "orders": 1, "revenue_paise": 49900}]
    assert o["activity"][0]["kind"] in ("purchase", "login", "signup")


def test_last_visit_is_later_than_the_login_when_the_student_stays_logged_in(env, db):
    from datetime import datetime, timedelta, timezone

    c = setup(env)
    signup_and_login(env, BOB)
    bob = c.get("/api/v1/me").json()["id"]
    login_owner(env)
    row = lambda: next(u for u in c.get("/api/v1/admin/users").json() if u["id"] == bob)
    before = row()
    assert datetime.fromisoformat(before["last_seen_at"]) == datetime.fromisoformat(before["last_login_at"])

    later = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(days=3)  # back without a new login
    db.add(PageView(visitor_id="v-bob-1234567", user_id=uuid.UUID(bob), path="/student", device="phone", created_at=later))
    db.commit()
    assert datetime.fromisoformat(row()["last_seen_at"]) == later
    assert row()["last_login_at"] == before["last_login_at"]  # the login time itself stays as it was
    person = c.get(f"/api/v1/admin/owner/people/{bob}").json()
    assert datetime.fromisoformat(person["last_seen"]) == later == datetime.fromisoformat(person["last_active"])


def test_a_new_signup_without_the_email_code_is_not_called_inactive():
    from datetime import datetime, timedelta, timezone

    from app.auth.csv_store import UserRecord
    from app.owner.stats import Person

    now = datetime(2026, 12, 28, 12, tzinfo=timezone.utc)
    joined = lambda ago, **kw: Person(UserRecord("x", "Bob", "bob@example.com", "", "", created_at=(now - ago).isoformat(), **kw))
    assert joined(timedelta(minutes=41)).tags(now) == ["New", "Email not confirmed", "No test yet"]
    assert "Inactive 30+ days" not in joined(timedelta(days=20)).tags(now)
    assert "Inactive 30+ days" in joined(timedelta(days=31)).tags(now)
    seen = (now - timedelta(days=1)).isoformat()
    assert joined(timedelta(days=60), email_verified_at=seen, last_login_at=seen).tags(now) == ["Active", "No test yet"]


def test_leaderboard_ranks_by_the_average_of_first_tries(env, db):
    from datetime import datetime, timedelta, timezone

    from app.models import Attempt, MockTest
    from app.models.enums import AttemptStatus, MockTestKind
    from app.owner.stats import IST
    c = setup(env)
    for who in (BOB, {**BOB, "name": "Chitra Rao", "email": "chitra@example.com", "phone": "+91 98765 00002"},
                {**BOB, "name": "Dev Nair", "email": "dev@example.com", "phone": "+91 98765 00003"}):
        assert c.post("/api/v1/auth/signup", json=who).status_code == 201
    login_owner(env)
    ids = {p["name"]: p["id"] for p in c.get("/api/v1/admin/owner/people").json()["items"]}
    asha = next(u.id for u in env["store"].all() if u.email.lower() == "asha@example.com")
    exam = db.query(Examination).filter_by(code="GATE_AG").one()
    tests = [MockTest(slug=f"t{i}", title=f"Test {i}", examination_id=exam.id, kind=MockTestKind.FULL_LENGTH, duration_minutes=60)
             for i in (1, 2)]
    db.add_all(tests)
    db.flush()
    noon = datetime.now(IST).replace(hour=0, minute=30, second=0, microsecond=0).astimezone(timezone.utc)

    def took(uid, test, score, days_ago=0, number=1, status=AttemptStatus.SUBMITTED):
        end = noon - timedelta(days=days_ago)
        done = status != AttemptStatus.IN_PROGRESS
        db.add(Attempt(user_id=uuid.UUID(uid), mock_test_id=test.id, status=status, started_at=end - timedelta(minutes=20) if done else end,
                       deadline_at=end + timedelta(hours=1), submitted_at=end if done else None, attempt_number=number,
                       paused_seconds=300, score=score if done else None, max_score=50 if done else None,
                       correct_count=10 if done else None, incorrect_count=5 if done else None, unanswered_count=0 if done else None))
    took(ids["Bob Singh"], tests[0], 40)
    took(ids["Bob Singh"], tests[1], 20, days_ago=1)
    took(ids["Chitra Rao"], tests[0], 35)
    took(ids["Chitra Rao"], tests[0], 50, number=2)  # a repeat does not lift the average
    took(ids["Dev Nair"], tests[0], 0, status=AttemptStatus.IN_PROGRESS)
    took(asha, tests[0], 50)  # an admin
    db.commit()

    get = lambda period: c.get("/api/v1/admin/owner/leaderboard", params={"period": period}).json()  # noqa: E731
    d = get("today")
    assert [(r["rank"], r["name"], r["average"], r["finished"], r["open"]) for r in d["rows"]] == [
        (1, "Bob Singh", 80.0, 1, 0), (2, "Chitra Rao", 70.0, 2, 0), (None, "Dev Nair", None, 0, 1)]
    assert (d["students"], d["finished"], d["open"], d["average"]) == (3, 3, 1, 75.0)
    assert d["rows"][0]["tests"][0]["minutes"] == 15 and d["rows"][0]["tests"][0]["exam"] == "GATE AG"
    assert [r["name"] for r in get("yesterday")["rows"]] == ["Bob Singh"]
    for period in ("week", "all"):
        assert [(r["name"], r["average"]) for r in get(period)["rows"]][:2] == [("Chitra Rao", 70.0), ("Bob Singh", 60.0)]
    assert c.get("/api/v1/admin/owner/leaderboard", params={"period": "x"}).status_code == 422
    c.post("/api/v1/auth/logout")
    assert c.get("/api/v1/admin/owner/leaderboard").status_code == 401
