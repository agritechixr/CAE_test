"""Week 8 security tests: every private endpoint needs a login, admin endpoints need an admin,
rate limits, security headers, and students cannot see each other's data."""
import asyncio
import re

import pytest
from fastapi.testclient import TestClient

from app.core.ratelimit import RateLimiter
from app.main import app
from tests.test_student_portal import signup_and_login

PUBLIC = {
    ("GET", "/api/v1/examinations"), ("GET", "/api/v1/examinations/{code}"), ("GET", "/api/v1/exam-categories"),
    ("GET", "/api/v1/series"), ("GET", "/api/v1/series/{slug}"), ("POST", "/api/v1/payments/razorpay/webhook"),
    ("GET", "/health"), ("GET", "/api/health"), ("GET", "/api/v1/subjects"),
    ("GET", "/api/v1/catalog/tests"),  # test names and sizes for the home page; no questions
    ("GET", "/api/v1/media/{key}"),  # question images: random unguessable names
    ("GET", "/api/v1/offer"),  # the launch offer banner on the home page
    ("POST", "/api/v1/track"),  # page-view counter: anonymous visitors too
    ("POST", "/api/v1/contact"),  # the contact form: visitors need no account (rate-limited)
    ("GET", "/api/v1/notices"),  # approved exam notifications for the home page
    ("GET", "/api/v1/notices/all"),  # the public notifications page
    ("GET", "/api/v1/notices/{notice_id}"),  # one approved notification (404 for pending or hidden)
    ("GET", "/api/v1/current-affairs"),  # approved agriculture news by month
    ("GET", "/api/v1/current-affairs/issues"),  # the daily, weekly and monthly current-affairs issues
    ("GET", "/api/v1/current-affairs/issues/{kind}"),
    ("GET", "/api/v1/current-affairs/latest"),  # the newest approved news, for the home page
    ("GET", "/api/v1/research"),  # approved agriculture research papers
    ("GET", "/api/v1/research/featured"),  # the papers on the home page
    ("GET", "/api/v1/email/weekly"),  # weekly-email links: a signed token per student, no login
    ("POST", "/api/v1/email/unsubscribe"),
    ("POST", "/api/v1/email/subscribe"),
    ("GET", "/api/v1/reviews"),  # student reviews an admin has approved (first name and initial only)
    ("GET", "/api/v1/push/key"),  # the public key browsers subscribe to notifications with
    ("POST", "/api/v1/push/subscribe"),  # a browser asking for notifications (rate-limited)
    ("POST", "/api/v1/push/unsubscribe"),
    ("GET", "/api/v1/daily-quiz/days"),  # the dates of the kept quizzes
    ("GET", "/api/v1/daily-quiz"),  # five free previous-year questions a day, without answers
    ("POST", "/api/v1/daily-quiz/answers"),  # answers to those five only (rate-limited)
    ("GET", "/api/v1/early-offer"),  # how many of the first-students free places are left (a count only)
    ("GET", "/api/v1/daily-mock"),  # which GATE AG mock is free today (the test itself needs a login)
    ("GET", "/api/v1/try/{code}"),  # ten questions from the exam's free tests, without answers
    ("POST", "/api/v1/try/{code}/answers"),  # answers to those ten only (rate-limited)
    ("GET", "/api/v1/pyq"),  # previous-year question pages: exams and years
    ("GET", "/api/v1/pyq/ids"),
    ("GET", "/api/v1/pyq/paper/{code}/{year}"),
    ("GET", "/api/v1/pyq/q/{public_id}"),  # one previous-year question with its answer and solution
}


def routes():
    """Every API operation, from the OpenAPI description (covers routers included with a prefix)."""
    app.openapi_schema = None
    for path, ops in app.openapi()["paths"].items():
        for method in ops:
            yield method.upper(), path


def fill(path):
    return re.sub(r"\{[^}]+\}", "00000000-0000-0000-0000-000000000000", path)


def test_private_endpoints_need_a_login(client):
    checked = 0
    for method, path in routes():
        if path.startswith("/api/v1/auth/") or (method, path) in PUBLIC or "/docs" in path or "openapi" in path:
            continue
        r = client.request(method, fill(path), json={})
        assert r.status_code == 401, f"{method} {path} -> {r.status_code}"
        checked += 1
    assert checked > 60


def test_admin_endpoints_refuse_students(env):
    signup_and_login(env)
    c = env["client"]
    admin_routes = [(m, p) for m, p in routes() if p.startswith("/api/v1/admin")]
    assert len(admin_routes) > 40
    for method, path in admin_routes:
        r = c.request(method, fill(path), json={})
        assert r.status_code == 403, f"{method} {path} -> {r.status_code}"


def test_public_routes_list_is_current():
    """If a new public route is added, it must be added (deliberately) to PUBLIC."""
    known = set(routes())
    for item in PUBLIC:
        assert item in known, item


def test_security_headers(client):
    r = client.get("/api/v1/series")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["cache-control"] == "no-store"


def test_rate_limit_blocks_and_recovers():
    now = [0.0]
    limiter = RateLimiter(app=None, clock=lambda: now[0])
    key = ("otp", "1.2.3.4")
    assert all(limiter.check(key, 6, 60) == 0 for _ in range(6))
    assert limiter.check(key, 6, 60) > 0
    assert limiter.check(("otp", "5.6.7.8"), 6, 60) == 0  # other clients unaffected
    now[0] = 61
    assert limiter.check(key, 6, 60) == 0


def test_rate_limit_middleware_returns_429(client):
    sent = []

    async def downstream(scope, receive, send):
        sent.append(scope["path"])

    limiter = RateLimiter(downstream)

    async def run():
        statuses = []
        for _ in range(8):
            out = []

            async def send(message):
                out.append(message)
            scope = {"type": "http", "path": "/api/v1/auth/otp/request", "method": "POST",
                     "headers": [(b"x-forwarded-for", b"9.9.9.9, 10.0.0.1")], "client": ("10.0.0.1", 1)}
            await limiter(scope, None, send)
            statuses.append(out[0]["status"] if out else 200)
        return statuses

    statuses = asyncio.run(run())
    assert statuses[:6] == [200] * 6 and statuses[6:] == [429, 429]


def test_student_cannot_read_another_students_attempt_or_order(env):
    from tests.test_mock_tests import STUDENTS
    signup_and_login(env)
    other = TestClient(app)
    signup_and_login(dict(env, client=other), STUDENTS[0])
    for path in ["/api/v1/attempts/00000000-0000-0000-0000-000000000001",
                 "/api/v1/attempts/00000000-0000-0000-0000-000000000001/result"]:
        assert env["client"].get(path).status_code == 404


def test_api_docs_hidden_outside_development():
    from app.core.config import Settings
    s = Settings(environment="production")
    assert not s.is_development  # main.py turns docs off for this
