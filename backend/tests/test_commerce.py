"""Week 7: test series, prices, coupons, Razorpay payments, webhooks and access."""
import hashlib
import hmac
import json
import uuid
from datetime import timedelta

import httpx
import pytest

from app.api.v1.series import get_gateway
from app.commerce.gateway import FakeGateway, RazorpayGateway
from app.core.config import Settings
from app.main import app
from tests.test_mock_tests import STUDENTS, bank, build_test, publish, student, tick  # noqa: F401  (fixtures)
from tests.test_questions import admin  # noqa: F401  (fixture)


def key():
    return uuid.uuid4().hex


def make_series(bank, tests, price=499, days=30, **extra):
    body = {"title": "GATE AG full test series", "exam_code": "GATE_AG", "price_rupees": price, "validity_days": days,
            "items": [{"test_id": t} for t in tests], **extra}
    r = bank["client"].post("/api/v1/admin/series", json=body)
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture()
def shop(bank, tick):
    """A published paid test, a published free demo test and a ₹499 series holding both."""
    paid = build_test(bank, title="Full mock 1", is_free=False)
    publish(bank, paid)
    demo = build_test(bank, title="Free demo mock")
    publish(bank, demo)
    series = make_series(bank, [paid, demo])
    return {**bank, "paid": paid, "demo": demo, "series": series, "tick": tick}


def slug_of(c, title):
    return next(t for t in c.get("/api/v1/tests?exam=GATE_AG").json() if t["title"] == title)


def buy(c, slug, coupon=None, idem=None):
    r = c.post(f"/api/v1/series/{slug}/orders", json={"idempotency_key": idem or key(), "coupon_code": coupon})
    assert r.status_code == 200, r.text
    return r.json()


def pay(c, order):
    r = c.post(f"/api/v1/orders/{order['order_id']}/simulate-payment")
    assert r.status_code == 200, r.text
    return r.json()


# ---------------- catalogue and access ----------------

def test_catalogue_is_public_and_paid_tests_are_locked(shop):
    s = student(shop, STUDENTS[0])
    from fastapi.testclient import TestClient
    anon = TestClient(app).get("/api/v1/series")
    assert anon.status_code == 200
    card = anon.json()[0]
    assert card["price_paise"] == 49900 and card["test_count"] == 2 and card["free_tests"] == 1 and card["access"] is None

    paid = slug_of(s, "Full mock 1")
    demo = slug_of(s, "Free demo mock")
    assert paid["locked"] and paid["unlock_with"][0]["slug"] == shop["series"]["slug"]
    assert not demo["locked"]
    assert s.post(f"/api/v1/tests/{paid['slug']}/start").status_code == 403
    assert s.post(f"/api/v1/tests/{demo['slug']}/start").status_code == 200  # free demo mock


def test_admin_sees_every_test_open_without_buying(shop):
    s = student(shop, STUDENTS[1])
    a = shop["client"]  # an admin
    slug = shop["series"]["slug"]
    assert a.get(f"/api/v1/series/{slug}").json()["admin_view"] is True
    assert a.get("/api/v1/series").json()[0]["admin_view"] is True
    assert s.get(f"/api/v1/series/{slug}").json()["admin_view"] is False
    paid = slug_of(a, "Full mock 1")
    assert not paid["locked"]
    r = a.post(f"/api/v1/tests/{paid['slug']}/start")
    assert r.status_code == 200, r.text
    assert slug_of(s, "Full mock 1")["locked"]  # students still need the pack


def test_admin_can_make_any_account_a_tester(shop):
    s = student(shop, STUDENTS[1])
    a = shop["client"]  # an admin
    me = a.get(f"/api/v1/admin/users?q={STUDENTS[1]['email']}").json()[0]
    assert s.patch(f"/api/v1/admin/users/{me['id']}", json={"role": "tester"}).status_code == 403  # not by themselves
    r = a.patch(f"/api/v1/admin/users/{me['id']}", json={"role": "tester"})
    assert r.status_code == 200 and r.json()["role"] == "tester"
    assert [u["role"] for u in a.get("/api/v1/admin/users?role=tester").json()] == ["tester"]

    paid = slug_of(s, "Full mock 1")
    assert not paid["locked"]  # a tester opens every test without buying
    assert s.post(f"/api/v1/tests/{paid['slug']}/start").status_code == 200
    assert s.get(f"/api/v1/series/{shop['series']['slug']}").json()["admin_view"] is True
    assert s.get("/api/v1/admin/users").status_code == 403  # but no admin pages
    assert s.get("/api/v1/admin/tests").status_code == 403

    assert a.patch(f"/api/v1/admin/users/{me['id']}", json={"role": "student"}).json()["role"] == "student"
    assert slug_of(s, "Full mock 1")["locked"]  # back to a student: locked again
    assert a.patch(f"/api/v1/admin/users/{me['id']}", json={"role": "owner"}).status_code == 422


def test_public_pages_see_every_exams_tests_with_the_right_lock(shop):
    """The public exam pages show any exam, so ?all=true lists tests outside the account's own exams, with the
    same lock as the test page: open for admins, testers and students with the pack; locked for other students."""
    a = shop["client"]
    s, t, buyer = (student(shop, d) for d in STUDENTS)
    me = a.get(f"/api/v1/admin/users?q={STUDENTS[1]['email']}").json()[0]
    assert a.patch(f"/api/v1/admin/users/{me['id']}", json={"role": "tester"}).status_code == 200
    pay(buyer, buy(buyer, shop["series"]["slug"]))
    for c in (a, s, t, buyer):  # everyone's own exam is BPSC AE; the test is a GATE AG one
        assert c.put("/api/v1/me/exams", json={"exam_codes": ["BPSC_AE"], "primary_exam": "BPSC_AE"}).status_code == 200
        assert "Full mock 1" not in [x["title"] for x in c.get("/api/v1/tests").json()]
    def locked(c):
        return next(x for x in c.get("/api/v1/tests?all=true").json() if x["title"] == "Full mock 1")["locked"]
    assert not locked(a) and not locked(t) and not locked(buyer)
    assert locked(s)


def test_buy_with_fake_gateway_unlocks_the_series(shop):
    s = student(shop, STUDENTS[0])
    checkout = buy(s, shop["series"]["slug"])
    assert checkout["amount_paise"] == 49900 and checkout["razorpay_order_id"].startswith("order_fake_")
    assert checkout["prefill"]["email"] == "ravi@example.com"
    order = pay(s, checkout)
    assert order["status"] == "paid" and order["payment_id"].startswith("pay_fake_")

    paid = slug_of(s, "Full mock 1")
    assert not paid["locked"]
    assert s.post(f"/api/v1/tests/{paid['slug']}/start").status_code == 200
    access = s.get("/api/v1/me/access").json()
    assert access[0]["active"] and access[0]["source"] == "purchase"
    assert s.get("/api/v1/me/orders").json()[0]["status"] == "paid"
    # paying again is refused; verifying again is harmless
    assert s.post(f"/api/v1/orders/{checkout['order_id']}/simulate-payment").status_code == 409


def test_double_click_makes_one_order(shop):
    s = student(shop, STUDENTS[0])
    idem = key()
    a = buy(s, shop["series"]["slug"], idem=idem)
    b = buy(s, shop["series"]["slug"], idem=idem)
    assert a["order_id"] == b["order_id"]
    assert len(s.get("/api/v1/me/orders").json()) == 1
    # another student cannot reuse the key
    other = student(shop, STUDENTS[1])
    r = other.post(f"/api/v1/series/{shop['series']['slug']}/orders", json={"idempotency_key": idem})
    assert r.status_code == 409


def test_validity_expiry_and_renewal(shop):
    s = student(shop, STUDENTS[0])
    pay(s, buy(s, shop["series"]["slug"]))
    first_end = s.get("/api/v1/me/access").json()[0]["valid_until"]
    shop["tick"].advance(days=10)
    pay(s, buy(s, shop["series"]["slug"]))  # renew while active: +30 days from the current end
    access = s.get("/api/v1/me/access").json()[0]
    from datetime import datetime
    gap = datetime.fromisoformat(access["valid_until"]) - datetime.fromisoformat(first_end)
    assert gap == timedelta(days=30)

    shop["tick"].advance(days=51)  # 61 days after purchase: expired
    paid = slug_of(s, "Full mock 1")
    assert paid["locked"]
    assert not s.get("/api/v1/me/access").json()[0]["active"]
    assert s.post(f"/api/v1/tests/{paid['slug']}/start").status_code == 403


def test_running_attempt_can_finish_after_expiry(shop):
    s = student(shop, STUDENTS[0])
    pay(s, buy(s, shop["series"]["slug"], idem=key()))
    paid = slug_of(s, "Full mock 1")
    attempt = s.post(f"/api/v1/tests/{paid['slug']}/start").json()["attempt_id"]
    # Access ends while the test is running (admin revokes it)
    user_id = shop["env"]["store"].find(email="ravi@example.com").id
    r = shop["client"].post("/api/v1/admin/access/revoke", json={"user_id": user_id,
                                                                  "series_slug": shop["series"]["slug"]})
    assert r.status_code == 200 and not r.json()["active"]
    assert s.post(f"/api/v1/tests/{paid['slug']}/start").json()["attempt_id"] == attempt
    assert s.post(f"/api/v1/attempts/{attempt}/submit", json={"answers": []}).status_code == 200


# ---------------- coupons ----------------

def coupon(bank, **body):
    r = bank["client"].post("/api/v1/admin/coupons", json={"code": "AGRI20", "kind": "percent", "value": 20, **body})
    assert r.status_code == 201, r.text
    return r.json()


def test_percent_coupon_and_one_use_per_student(shop):
    coupon(shop, max_discount_rupees=80)
    s = student(shop, STUDENTS[0])
    slug = shop["series"]["slug"]
    q = s.post(f"/api/v1/series/{slug}/quote", json={"coupon_code": "agri20"}).json()
    assert (q["discount_paise"], q["amount_paise"]) == (8000, 41900)  # 20% = ₹99.80, capped at ₹80
    order = pay(s, buy(s, slug, coupon="AGRI20"))
    assert order["amount_paise"] == 41900 and order["coupon_code"] == "AGRI20"
    r = s.post(f"/api/v1/series/{slug}/quote", json={"coupon_code": "AGRI20"})
    assert r.status_code == 422 and "already used" in r.json()["detail"]
    assert shop["client"].get("/api/v1/admin/coupons").json()[0]["redemptions"] == 1


def test_coupon_rules(shop):
    s = student(shop, STUDENTS[0])
    slug = shop["series"]["slug"]

    def quote(code):
        return s.post(f"/api/v1/series/{slug}/quote", json={"coupon_code": code})

    assert quote("NOPE").status_code == 422
    coupon(shop, code="FLAT100", kind="flat", value=100)
    assert quote("FLAT100").json()["amount_paise"] == 39900
    coupon(shop, code="BIG", kind="flat", value=100, min_order_rupees=1000)
    assert "at least ₹1,000" in quote("BIG").json()["detail"]
    coupon(shop, code="OLD", valid_until=(shop["tick"].now - timedelta(days=1)).isoformat())
    assert "expired" in quote("OLD").json()["detail"]
    coupon(shop, code="ONCE", max_redemptions=1)
    pay(s, buy(s, slug, coupon="ONCE"))
    other = student(shop, STUDENTS[1])
    assert "fully used" in other.post(f"/api/v1/series/{slug}/quote", json={"coupon_code": "ONCE"}).json()["detail"]
    r = shop["client"].post("/api/v1/admin/coupons", json={"code": "X150", "kind": "percent", "value": 150})
    assert r.status_code == 422


def test_full_discount_coupon_grants_access_without_payment(shop):
    coupon(shop, code="FREEBETA", value=100)
    s = student(shop, STUDENTS[0])
    checkout = buy(s, shop["series"]["slug"], coupon="FREEBETA")
    assert checkout["status"] == "paid" and checkout["amount_paise"] == 0 and checkout["razorpay_order_id"] is None
    assert s.get("/api/v1/me/access").json()[0]["active"]


# ---------------- free series, admin grants, sales ----------------

def test_free_series_enrolment(shop):
    free = make_series(shop, [shop["paid"]], price=0, is_free=True, title="Free practice pack")
    s = student(shop, STUDENTS[0])
    r = s.post(f"/api/v1/series/{free['slug']}/orders", json={"idempotency_key": key()})
    assert r.status_code == 422
    r = s.post(f"/api/v1/series/{free['slug']}/enroll")
    assert r.status_code == 200 and r.json()["source"] == "free"
    assert not slug_of(s, "Full mock 1")["locked"]
    assert s.post(f"/api/v1/series/{shop['series']['slug']}/enroll").status_code == 422  # paid one


def test_admin_grant_sales_and_series_rules(shop):
    student(shop, STUDENTS[2])
    a = shop["client"]
    r = a.post("/api/v1/admin/access/grant", json={"identifier": "93333 33333", "series_slug": shop["series"]["slug"],
                                                    "days": 15, "note": "Topper scholarship"})
    assert r.status_code == 200 and r.json()["source"] == "admin_grant" and r.json()["user_name"] == "Arjun Singh"
    assert a.post("/api/v1/admin/access/grant", json={"identifier": "nobody@example.com",
                                                      "series_slug": shop["series"]["slug"], "days": 5}).status_code == 404

    s = student(shop, STUDENTS[0])
    pay(s, buy(s, shop["series"]["slug"]))
    sales = a.get("/api/v1/admin/sales").json()
    assert sales["paid_orders"] == 1 and sales["revenue_paise"] == 49900 and sales["active_students"] == 2
    assert a.get("/api/v1/admin/orders").json()[0]["user_email"] == "ravi@example.com"
    assert len(a.get(f"/api/v1/admin/access?series={shop['series']['slug']}").json()) == 2
    detail = a.get(f"/api/v1/admin/series/{shop['series']['id']}").json()
    assert detail["paid_orders"] == 1 and detail["students_with_access"] == 2
    # a series with orders cannot be deleted; an unsold one can
    assert a.delete(f"/api/v1/admin/series/{shop['series']['id']}").status_code == 409
    spare = make_series(shop, [], title="Empty pack")
    assert "no tests" in spare["warnings"][0]
    assert a.delete(f"/api/v1/admin/series/{spare['id']}").status_code == 204
    # students cannot use admin endpoints
    assert s.get("/api/v1/admin/orders").status_code == 403
    r = a.post("/api/v1/admin/series", json={"title": "Too cheap", "exam_code": "GATE_AG", "price_rupees": 0.5,
                                             "validity_days": 10})
    assert r.status_code == 422


def test_hidden_series_cannot_be_bought(shop):
    a = shop["client"]
    body = {"title": "GATE AG full test series", "exam_code": "GATE_AG", "price_rupees": 499, "validity_days": 30,
            "is_active": False, "items": [{"test_id": shop["paid"]}]}
    assert a.put(f"/api/v1/admin/series/{shop['series']['id']}", json=body).status_code == 200
    s = student(shop, STUDENTS[0])
    assert s.get("/api/v1/series").json() == []
    r = s.post(f"/api/v1/series/{shop['series']['slug']}/orders", json={"idempotency_key": key()})
    assert r.status_code == 404


def test_scheduled_series_test_unlocks_on_its_date(shop):
    a = shop["client"]
    later = (shop["tick"].now + timedelta(days=7)).isoformat()
    body = {"title": "GATE AG full test series", "exam_code": "GATE_AG", "price_rupees": 499, "validity_days": 30,
            "items": [{"test_id": shop["paid"], "available_from": later}]}
    assert a.put(f"/api/v1/admin/series/{shop['series']['id']}", json=body).status_code == 200
    s = student(shop, STUDENTS[0])
    pay(s, buy(s, shop["series"]["slug"]))
    assert slug_of(s, "Full mock 1")["locked"]
    shop["tick"].advance(days=7)
    assert not slug_of(s, "Full mock 1")["locked"]


# ---------------- Razorpay (real gateway against a mocked Razorpay API) ----------------

KEY_ID, KEY_SECRET, HOOK_SECRET = "rzp_test_abc", "key-secret", "hook-secret"


def sign(secret, message: bytes):
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


class FakeRazorpay:
    """Pretends to be api.razorpay.com."""

    def __init__(self):
        self.orders, self.payments, self.calls = {}, {}, []

    def handler(self, request: httpx.Request):
        assert request.headers["authorization"].startswith("Basic ")
        self.calls.append((request.method, request.url.path))
        path = request.url.path.removeprefix("/v1")
        if request.method == "POST" and path == "/orders":
            body = json.loads(request.content)
            oid = f"order_{len(self.orders) + 1:014d}"
            self.orders[oid] = body
            return httpx.Response(200, json={"id": oid, "amount": body["amount"], "status": "created"})
        if request.method == "GET" and path.startswith("/payments/"):
            pid = path.split("/")[2]
            if pid not in self.payments:
                return httpx.Response(400, json={"error": {"description": "The id provided does not exist"}})
            return httpx.Response(200, json=self.payments[pid])
        if request.method == "POST" and path.endswith("/capture"):
            pid = path.split("/")[2]
            self.payments[pid]["status"] = "captured"
            return httpx.Response(200, json=self.payments[pid])
        return httpx.Response(404, json={"error": {"description": "unexpected"}})

    def customer_pays(self, order_id, amount, status="authorized"):
        pid = f"pay_{len(self.payments) + 1:014d}"
        self.payments[pid] = {"id": pid, "order_id": order_id, "amount": amount, "status": status, "method": "upi"}
        return pid, sign(KEY_SECRET, f"{order_id}|{pid}".encode())


@pytest.fixture()
def razorpay(shop):
    fake = FakeRazorpay()
    gw = RazorpayGateway(KEY_ID, KEY_SECRET, HOOK_SECRET, client=httpx.Client(transport=httpx.MockTransport(fake.handler)))
    app.dependency_overrides[get_gateway] = lambda: gw
    return fake


def test_razorpay_checkout_verification(shop, razorpay):
    s = student(shop, STUDENTS[0])
    checkout = buy(s, shop["series"]["slug"])
    assert checkout["key_id"] == KEY_ID and checkout["provider"] == "razorpay"
    rz_order = checkout["razorpay_order_id"]
    assert razorpay.orders[rz_order]["amount"] == 49900
    pid, sig = razorpay.customer_pays(rz_order, 49900)
    url = f"/api/v1/orders/{checkout['order_id']}/verify"

    bad = s.post(url, json={"razorpay_order_id": rz_order, "razorpay_payment_id": pid, "razorpay_signature": "0" * 64})
    assert bad.status_code == 400
    assert s.get("/api/v1/me/access").json() == []

    r = s.post(url, json={"razorpay_order_id": rz_order, "razorpay_payment_id": pid, "razorpay_signature": sig})
    assert r.status_code == 200 and r.json()["status"] == "paid"
    assert ("POST", f"/v1/payments/{pid}/capture") in razorpay.calls  # authorised payment was captured
    assert s.get("/api/v1/me/access").json()[0]["active"]
    # the simulate endpoint does not exist with the real gateway
    assert s.post(f"/api/v1/orders/{checkout['order_id']}/simulate-payment").status_code == 404


def test_razorpay_wrong_amount_is_refused(shop, razorpay):
    s = student(shop, STUDENTS[0])
    checkout = buy(s, shop["series"]["slug"])
    pid, sig = razorpay.customer_pays(checkout["razorpay_order_id"], 100, status="captured")
    r = s.post(f"/api/v1/orders/{checkout['order_id']}/verify", json={
        "razorpay_order_id": checkout["razorpay_order_id"], "razorpay_payment_id": pid, "razorpay_signature": sig})
    assert r.status_code == 409
    assert s.get("/api/v1/me/access").json() == []


def webhook(c, payload, secret=HOOK_SECRET, event_id=None):
    body = json.dumps(payload).encode()
    headers = {"x-razorpay-signature": sign(secret, body), "content-type": "application/json"}
    if event_id:
        headers["x-razorpay-event-id"] = event_id
    return c.post("/api/v1/payments/razorpay/webhook", content=body, headers=headers)


def captured_event(order_id, pid, amount, event="payment.captured"):
    return {"event": event, "payload": {"payment": {"entity": {"id": pid, "order_id": order_id, "amount": amount,
                                                               "status": "captured", "method": "card"}}}}


def test_webhook_grants_access_when_browser_never_returns(shop, razorpay):
    s = student(shop, STUDENTS[0])
    checkout = buy(s, shop["series"]["slug"])
    pid, _ = razorpay.customer_pays(checkout["razorpay_order_id"], 49900, status="captured")
    event = captured_event(checkout["razorpay_order_id"], pid, 49900)

    assert webhook(s, event, secret="wrong", event_id="evt_bad").status_code == 400
    assert s.get("/api/v1/me/access").json() == []

    r = webhook(s, event, event_id="evt_1")
    assert r.json() == {"status": "processed"}
    assert webhook(s, event, event_id="evt_1").json() == {"status": "duplicate"}  # Razorpay retry
    assert webhook(s, event, event_id="evt_2").json() == {"status": "processed"}  # same payment, new event: no-op
    assert s.get("/api/v1/me/access").json()[0]["active"]
    assert len([o for o in s.get("/api/v1/me/orders").json() if o["status"] == "paid"]) == 1
    assert shop["client"].get("/api/v1/admin/coupons").status_code == 200
    # browser verify afterwards is harmless
    r = s.post(f"/api/v1/orders/{checkout['order_id']}/verify", json={
        "razorpay_order_id": checkout["razorpay_order_id"], "razorpay_payment_id": pid,
        "razorpay_signature": sign(KEY_SECRET, f"{checkout['razorpay_order_id']}|{pid}".encode())})
    assert r.status_code == 200 and r.json()["status"] == "paid"


def test_webhook_failure_and_refund(shop, razorpay):
    s = student(shop, STUDENTS[0])
    first = buy(s, shop["series"]["slug"])
    fail = {"event": "payment.failed", "payload": {"payment": {"entity": {
        "id": "pay_x", "order_id": first["razorpay_order_id"], "amount": 49900, "error_description": "Card declined"}}}}
    assert webhook(s, fail, event_id="evt_f").status_code == 200
    assert s.get("/api/v1/me/orders").json()[0]["failure_reason"] == "Card declined"

    second = buy(s, shop["series"]["slug"])
    pid, _ = razorpay.customer_pays(second["razorpay_order_id"], 49900, status="captured")
    webhook(s, captured_event(second["razorpay_order_id"], pid, 49900), event_id="evt_ok")
    assert s.get("/api/v1/me/access").json()[0]["active"]
    webhook(s, captured_event(second["razorpay_order_id"], pid, 49900, event="payment.refunded"), event_id="evt_r")
    assert not s.get("/api/v1/me/access").json()[0]["active"]
    statuses = {o["order_id"]: o["status"] for o in s.get("/api/v1/me/orders").json()}
    assert statuses == {first["order_id"]: "failed", second["order_id"]: "refunded"}


def test_razorpay_errors_are_reported(shop):
    def down(request):
        return httpx.Response(500, json={"error": {"description": "Server error"}})
    gw = RazorpayGateway(KEY_ID, KEY_SECRET, HOOK_SECRET, client=httpx.Client(transport=httpx.MockTransport(down)))
    app.dependency_overrides[get_gateway] = lambda: gw
    s = student(shop, STUDENTS[0])
    r = s.post(f"/api/v1/series/{shop['series']['slug']}/orders", json={"idempotency_key": key()})
    assert r.status_code == 502
    assert s.get("/api/v1/me/orders").json()[0]["status"] == "failed"


# ---------------- configuration safety ----------------

def test_production_refuses_the_fake_gateway():
    base = dict(secret_key="x" * 40, environment="production", database_url="postgresql+psycopg://u:p@db/agri",
                cors_origins="https://example.in", otp_delivery="email", smtp_host="smtp.example.in",
                smtp_from="no-reply@example.in")
    with pytest.raises(Exception, match="(?i)razorpay"):
        Settings(**base, payments_provider="fake").check_production_safety()
    with pytest.raises(Exception, match="(?i)razorpay"):
        Settings(**base, payments_provider="razorpay").check_production_safety()
    from app.commerce import gateway
    with pytest.raises(gateway.GatewayError):
        gateway.from_settings(Settings(**base, payments_provider="fake"))
    assert isinstance(gateway.from_settings(Settings(environment="development", payments_provider="fake")), FakeGateway)


def test_admin_grant_works_for_a_pack_not_on_sale_but_purchases_do_not(shop):
    """Testers can be given a pack that is not on sale yet; a pack taken off sale still stops purchases."""
    a = shop["client"]
    buyer = student(shop, STUDENTS[0])
    pay(buyer, buy(buyer, shop["series"]["slug"]))
    tester = student(shop, STUDENTS[1])
    r = a.post("/api/v1/admin/access/grant", json={"identifier": STUDENTS[1]["email"],
                                                    "series_slug": shop["series"]["slug"], "days": 30,
                                                    "note": "tester"})
    assert r.status_code == 200
    body = {"title": "GATE AG full test series", "exam_code": "GATE_AG", "price_rupees": 499, "validity_days": 30,
            "is_active": False, "items": [{"test_id": shop["paid"]}]}
    assert a.put(f"/api/v1/admin/series/{shop['series']['id']}", json=body).status_code == 200
    paid = slug_of(tester, "Full mock 1")
    assert tester.post(f"/api/v1/tests/{paid['slug']}/start").status_code == 200
    assert buyer.post(f"/api/v1/tests/{paid['slug']}/start").status_code == 403


def test_launch_offer_for_the_first_buyers(shop):
    c, slug = shop["client"], shop["series"]["slug"]
    assert c.get("/api/v1/offer").json() is None  # no launch coupon yet
    coupon(shop, code="LAUNCH50", value=50, max_redemptions=1)
    offer = c.get("/api/v1/offer").json()
    assert (offer["code"], offer["percent"], offer["left"], offer["total"]) == ("LAUNCH50", 50, 1, 1)
    card = next(s for s in c.get("/api/v1/series").json() if s["slug"] == slug)
    assert card["offer_code"] == "LAUNCH50" and card["offer_price_paise"] == 24950
    assert card["contents"]["full_length"] == 2
    assert card["open_contents"]["full_length"] >= 1 and card["coming"] >= 0  # home cards: open today + coming
    s = student(shop, STUDENTS[0])
    assert pay(s, buy(s, slug, coupon="LAUNCH50"))["amount_paise"] == 24950
    # All places taken: the banner goes and the pack shows its normal price.
    assert c.get("/api/v1/offer").json() is None
    card = next(x for x in c.get("/api/v1/series").json() if x["slug"] == slug)
    assert card["offer_code"] is None and card["offer_price_paise"] is None


# ---------------- manual UPI ----------------

def upi_mode(shop):
    from app.core.config import get_settings
    settings = app.dependency_overrides[get_settings]()
    settings.payments_provider, settings.upi_id, settings.upi_name = "upi", "shop@upi", "Shop Owner"
    from app.commerce import gateway
    app.dependency_overrides[get_gateway] = lambda: gateway._upi


def test_upi_mode_shows_the_upi_id_and_takes_payment_details(shop):
    upi_mode(shop)
    s = student(shop, STUDENTS[0])
    slug = shop["series"]["slug"]
    detail = s.get(f"/api/v1/series/{slug}").json()
    assert detail["payments_mode"] == "upi" and detail["upi_id"] == "shop@upi" and detail["upi_name"] == "Shop Owner"
    # no online checkout and no simulated payment for a paid pack
    r = s.post(f"/api/v1/series/{slug}/orders", json={"idempotency_key": key()})
    assert r.status_code == 422 and "UPI" in r.json()["detail"]
    assert s.get("/api/v1/me/orders").json() == []
    # the student sends the UPI reference number: filed for the admin, nothing unlocked
    bad = s.post(f"/api/v1/series/{slug}/upi-claim", json={"utr": "12345", "phone": "9876543210", "amount_rupees": 499})
    assert bad.status_code == 422
    r = s.post(f"/api/v1/series/{slug}/upi-claim",
               json={"utr": "412345678901", "phone": "9876543210", "amount_rupees": 499})
    assert r.status_code == 201, r.text
    assert s.get("/api/v1/me/access").json() == []
    msgs = shop["client"].get("/api/v1/admin/messages").json()["items"]
    assert "412345678901" in msgs[0]["message"] and msgs[0]["phone"] == "9876543210"
    for _ in range(4):
        s.post(f"/api/v1/series/{slug}/upi-claim", json={"utr": "412345678901", "phone": "9876543210", "amount_rupees": 499})
    assert s.post(f"/api/v1/series/{slug}/upi-claim",
                  json={"utr": "412345678901", "phone": "9876543210", "amount_rupees": 499}).status_code == 429


def test_a_student_who_has_the_pack_is_not_asked_to_pay_again(shop):
    upi_mode(shop)
    s = student(shop, STUDENTS[0])
    slug = shop["series"]["slug"]
    claim = {"utr": "412345678901", "phone": "9876543210", "amount_rupees": 499}
    def give(who, days):
        r = shop["client"].post("/api/v1/admin/access/grant",
                                json={"identifier": who["email"], "series_slug": slug, "days": days})
        assert r.status_code < 300, r.text
    give(STUDENTS[0], 365)
    r = s.post(f"/api/v1/series/{slug}/upi-claim", json=claim)
    assert r.status_code == 409 and "nothing to pay" in r.json()["detail"]
    assert shop["client"].get("/api/v1/admin/messages").json()["items"] == []
    # in the last 30 days the pack can be extended
    other = student(shop, STUDENTS[1])
    give(STUDENTS[1], 20)
    assert other.post(f"/api/v1/series/{slug}/upi-claim", json=claim).status_code == 201


def test_upi_mode_full_coupon_still_unlocks_and_claims_need_upi_mode(shop):
    s = student(shop, STUDENTS[1])
    slug = shop["series"]["slug"]
    assert s.post(f"/api/v1/series/{slug}/upi-claim",
                  json={"utr": "412345678901", "phone": "9876543210", "amount_rupees": 499}).status_code == 404
    upi_mode(shop)
    coupon(shop, code="PAIDUPI1", value=100, max_uses=1)
    checkout = buy(s, slug, coupon="PAIDUPI1")
    assert checkout["status"] == "paid" and checkout["amount_paise"] == 0
    assert s.get("/api/v1/me/access").json()[0]["active"]


def test_production_accepts_upi_with_an_id():
    base = dict(secret_key="x" * 40, environment="production", database_url="postgresql+psycopg://u:p@db/agri",
                cors_origins="https://example.in", otp_delivery="email", smtp_host="smtp.example.in",
                smtp_from="no-reply@example.in")
    with pytest.raises(Exception, match="UPI_ID"):
        Settings(**base, payments_provider="upi").check_production_safety()
    Settings(**base, payments_provider="upi", upi_id="shop@upi").check_production_safety()


# ---------------- a coupon for one student ----------------

def test_coupon_for_one_student_only(shop):
    ravi = student(shop, STUDENTS[0])
    meena = student(shop, STUDENTS[1])
    a = shop["client"]
    slug = shop["series"]["slug"]
    # the student must have signed up
    r = a.post("/api/v1/admin/coupons", json={"code": "NOBODY50", "kind": "percent", "value": 50,
                                              "student": "nobody@example.com"})
    assert r.status_code == 422
    c = coupon(shop, code="RAVI-X7K2", value=60, max_redemptions=1, student=STUDENTS[0]["email"])
    assert c["student"] == STUDENTS[0]["email"]
    assert a.get("/api/v1/admin/coupons").json()[0]["student"] == STUDENTS[0]["email"]
    # someone else cannot use it
    r = meena.post(f"/api/v1/series/{slug}/quote", json={"coupon_code": "RAVI-X7K2"})
    assert r.status_code in (400, 422) and "not for your account" in r.json()["detail"]
    # the student can
    q = ravi.post(f"/api/v1/series/{slug}/quote", json={"coupon_code": "RAVI-X7K2"}).json()
    assert q["discount_paise"] == 49900 * 60 // 100
    # by mobile number as well, and switching it off keeps the student
    c2 = coupon(shop, code="MEENA-9QWE", value=100, student="9222222222")
    assert c2["student"]
    body = {"code": "MEENA-9QWE", "kind": "percent", "value": 100, "student": c2["student"], "is_active": False}
    assert a.put(f"/api/v1/admin/coupons/{c2['id']}", json=body).json()["student"] == c2["student"]
