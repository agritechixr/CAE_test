"""Public freebies: today's free GATE AG mock, ten questions to try without signing in, previous-year question pages."""
from fastapi.testclient import TestClient

from app.main import app
from tests.test_mock_tests import STUDENTS, bank, build_test, publish, student, tick  # noqa: F401  (fixtures)
from tests.test_practice import _pyqs
from tests.test_questions import admin  # noqa: F401  (fixture)


def test_daily_gate_mock_is_free_from_10am_to_midnight_then_changes(bank, tick, monkeypatch):
    from app.mocktests import daily
    monkeypatch.setattr(daily, "EXAM", "GATE_AG")
    first = build_test(bank, title="GATE AG full mock A", is_free=False)
    second = build_test(bank, title="GATE AG full mock B", is_free=False)
    for t in (first, second):
        publish(bank, t)
    visitor = TestClient(app)
    s = student(bank, STUDENTS[0])

    # 15:30 India time (the test clock starts at 10:00 UTC): open
    today = visitor.get("/api/v1/daily-mock").json()
    assert today["open"] and today["exam_code"] == "GATE_AG" and today["title"].startswith("GATE AG full mock")
    cards = {t["title"]: t for t in s.get("/api/v1/tests?exam=GATE_AG").json()}
    other = next(x for x in cards if x != today["title"])
    assert not cards[today["title"]]["locked"] and cards[other]["locked"]
    assert s.post(f"/api/v1/tests/{today['slug']}/start").status_code == 200
    assert s.post(f"/api/v1/tests/{cards[other]['slug']}/start").status_code == 403

    # next day 09:00 India time: closed until 10:00, and it is the other test
    tick.advance(hours=18)  # 04:00 UTC = 09:30 IST
    tomorrow = visitor.get("/api/v1/daily-mock").json()
    assert not tomorrow["open"] and tomorrow["slug"] != today["slug"]
    assert {t["title"]: t for t in s.get("/api/v1/tests?exam=GATE_AG").json()}[tomorrow["title"]]["locked"]
    tick.advance(hours=1)  # 10:30 IST
    assert visitor.get("/api/v1/daily-mock").json()["open"]


def test_try_ten_questions_without_signing_in(bank, tick):
    t = build_test(bank, title="GATE AG free mock")  # free: its MCQs can be tried
    publish(bank, t)
    visitor = TestClient(app)
    got = visitor.get("/api/v1/try/GATE_AG").json()
    assert 1 <= len(got["questions"]) <= 10
    assert "is_correct" not in str(got)  # answers stay on the server
    q = got["questions"][0]
    r = visitor.post("/api/v1/try/gate_ag/answers", json={"date": got["date"], "answers": {q["id"]: 0}}).json()
    assert r["total"] == len(got["questions"]) and r["answers"][0]["correct_position"] >= 0
    assert visitor.get("/api/v1/try/NOPE").status_code == 404
    old = visitor.post("/api/v1/try/GATE_AG/answers", json={"date": "2020-01-01", "answers": {}})
    assert old.status_code == 409


def test_previous_year_question_pages(admin):
    _pyqs(admin, 3)
    visitor = TestClient(app)
    exams = visitor.get("/api/v1/pyq").json()
    gate = next(e for e in exams if e["code"] == "GATE_AG")
    assert gate["years"] == [{"year": 2020, "count": 3}]
    paper = visitor.get("/api/v1/pyq/paper/GATE_AG/2020").json()
    assert [q["number"] for q in paper["questions"]] == [0, 1, 2]
    one = visitor.get(f"/api/v1/pyq/q/{paper['questions'][1]['id']}").json()
    assert one["short_name"] == "GATE AG" and one["year"] == 2020 and one["solution"]
    assert any(o["is_correct"] for o in one["options"])
    assert one["prev"]["number"] == 0 and one["next"]["number"] == 2
    assert len(visitor.get("/api/v1/pyq/ids").json()) == 3
    assert visitor.get("/api/v1/pyq/paper/GATE_AG/1900").status_code == 404
    assert visitor.get("/api/v1/pyq/q/00000000-0000-0000-0000-000000000000").status_code == 404
