"""Separately timed sections (CWC pattern): sections open one after another on their own clocks."""
from datetime import datetime
from decimal import Decimal

from tests.test_mock_tests import STUDENTS, bank, publish, student, tick  # noqa: F401  (fixtures)
from tests.test_questions import admin  # noqa: F401  (fixture)


def timed_test(bank, minutes=(10, 10, 10), duration=30):
    c = bank["client"]
    t = c.post("/api/v1/admin/tests", json={"title": "Sectional mock", "exam_code": "GATE_AG", "kind": "full_length",
                                            "duration_minutes": duration, "is_free": True})
    assert t.status_code == 201, t.text
    tid = t.json()["id"]
    sections = [{"name": name, "marking_scheme_code": "GATE", "duration_minutes": m,
                 "questions": [{"question_id": bank[key]["public_id"], "marks": "1" if key == "mcq" else "2"}]}
                for name, key, m in zip(("Technical", "Multiple", "Numerical"), ("mcq", "msq", "nat"), minutes)]
    r = c.put(f"/api/v1/admin/tests/{tid}/sections", json={"sections": sections})
    assert r.status_code == 200, r.text
    return tid


def ans(qid, seq, **kw):
    return {"answers": [{"question_id": qid, "seq": seq, **kw}]}


def test_section_times_must_cover_the_test(bank):
    tid = timed_test(bank, minutes=(10, 10, 5))
    r = bank["client"].post(f"/api/v1/admin/tests/{tid}/status", json={"action": "publish"})
    assert r.status_code >= 400 and "add up to 25" in r.json()["detail"]


def test_saving_sections_without_times_keeps_them(bank):
    c = bank["client"]
    tid = timed_test(bank)
    detail = c.get(f"/api/v1/admin/tests/{tid}").json()
    assert [s["duration_minutes"] for s in detail["sections"]] == [10, 10, 10]
    body = {"sections": [{"name": s["name"], "marking_scheme_code": s["marking_scheme_code"],
                          "questions": [{"question_id": q["question_id"], "marks": q["marks"]} for q in s["questions"]]}
                         for s in detail["sections"]]}
    assert c.put(f"/api/v1/admin/tests/{tid}/sections", json=body).status_code == 200
    assert [s["duration_minutes"] for s in c.get(f"/api/v1/admin/tests/{tid}").json()["sections"]] == [10, 10, 10]


def test_sections_open_one_after_another(bank, tick):
    t = publish(bank, timed_test(bank))
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    aid = paper["attempt_id"]
    assert paper["section_minutes"] == [10, 10, 10] and paper["current_section"] == 0
    assert [q["type"] for q in paper["questions"]] == ["MCQ"]  # only the open section is served
    mcq = paper["questions"][0]["id"]
    assert s.put(f"/api/v1/attempts/{aid}/answers", json=ans(mcq, 1, selected=[0])).json()["saved"] == 1

    tick.advance(minutes=10, seconds=20)  # section 1 closed by the clock; its late saves still count briefly
    paper = s.get(f"/api/v1/attempts/{aid}").json()
    assert paper["current_section"] == 1 and [q["type"] for q in paper["questions"]] == ["MSQ"]
    assert s.put(f"/api/v1/attempts/{aid}/answers", json=ans(mcq, 2, selected=[1])).json()["saved"] == 1
    tick.advance(minutes=1)
    r = s.put(f"/api/v1/attempts/{aid}/answers", json=ans(mcq, 3, selected=[0]))
    assert r.json()["saved"] == 0 and r.json()["ignored"] == 1  # closed for good
    msq = paper["questions"][0]["id"]
    assert s.put(f"/api/v1/attempts/{aid}/answers", json=ans(msq, 4, selected=[0, 2])).json()["saved"] == 1

    # Move on early: the unused minutes are lost and the whole test ends sooner.
    paper = s.post(f"/api/v1/attempts/{aid}/next-section", json={"answers": []}).json()
    assert paper["current_section"] == 2 and [q["type"] for q in paper["questions"]] == ["NAT"]
    started = datetime.fromisoformat(paper["server_time"])
    assert (datetime.fromisoformat(paper["deadline_at"]) - started).total_seconds() == 600
    nat = paper["questions"][0]["id"]
    # The last section has nowhere to move on to.
    r = s.post(f"/api/v1/attempts/{aid}/next-section", json=ans(nat, 5, nat_value="2.5"))
    assert r.status_code == 409 and "last section" in r.json()["detail"]
    result = s.post(f"/api/v1/attempts/{aid}/submit", json=ans(nat, 6, nat_value="2.5")).json()
    # MCQ answered B (wrong, GATE scheme -1/3), MSQ right (2), NAT right (2).
    assert result["status"] == "submitted"
    assert Decimal(result["score"]) == Decimal("3.6667")


def test_unanswered_sections_run_out_and_the_test_submits(bank, tick):
    t = publish(bank, timed_test(bank))
    s = student(bank, STUDENTS[1])
    aid = s.post(f"/api/v1/tests/{t['slug']}/start").json()["attempt_id"]
    tick.advance(minutes=25)
    assert s.get(f"/api/v1/attempts/{aid}").json()["current_section"] == 2
    tick.advance(minutes=6, seconds=30)
    r = s.put(f"/api/v1/attempts/{aid}/answers", json={"answers": []})
    assert r.status_code == 409
    assert s.get(f"/api/v1/attempts/{aid}/result").json()["status"] == "auto_submitted"
