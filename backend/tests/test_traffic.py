"""Admin → Statistics: counts from page views, staff left out."""
from fastapi.testclient import TestClient

from app.main import app
from tests.test_mock_tests import STUDENTS, bank, student, tick  # noqa: F401  (fixtures)
from tests.test_questions import admin  # noqa: F401  (fixture)

UA = {"user-agent": "Mozilla/5.0 (Linux; Android 14) Mobile"}


def view(c, vid, path, **extra):
    r = c.post("/api/v1/track", json={"visitor_id": vid, "path": path, **extra}, headers=UA)
    assert r.status_code == 204


def test_statistics_count_visits_sources_and_the_funnel(bank):
    visitor = TestClient(app)
    view(visitor, "visitor-1", "/", referrer="https://www.google.com/search?q=gate")
    view(visitor, "visitor-1", "/mock-tests/GATE_AG")
    view(visitor, "visitor-2", "/pyq/GATE_AG/2022", utm_source="telegram:promo")
    view(visitor, "visitor-2", "/signup")
    s = student(bank, STUDENTS[0])
    view(s, "visitor-3", "/student")
    a = bank["client"]  # an admin: never counted, nor anything else from their browser
    view(a, "visitor-4", "/")
    stats = a.get("/api/v1/admin/stats?days=7").json()
    k = stats["kpis"]
    assert k["visitors"] == 3 and k["page_views"] == 5 and k["new_visitors"] == 3 and k["logged_in"] == 1
    assert k["signups"] == 1 and len(stats["daily"]) == 7 and sum(stats["hours"]) == 3
    sources = {r["label"]: r["value"] for r in stats["sources"]}
    assert sources["Google"] == 1 and sources["Telegram"] == 1
    assert stats["campaigns"] == [{"label": "Exam posters", "value": 1}]
    assert {r["label"] for r in stats["exams"]} == {"GATE AG"}
    assert [f["value"] for f in stats["funnel"]][:3] == [3, 1, 1]
    assert s.get("/api/v1/admin/stats").status_code == 403  # admins only
