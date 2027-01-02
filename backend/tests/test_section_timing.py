"""Separately timed sections (CWC pattern): each section has its own time bank; the student can switch sections."""
import uuid
from decimal import Decimal

from app.models import Attempt

from tests.test_mock_tests import STUDENTS, bank, present, publish, student, tick  # noqa: F401  (fixtures)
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


def test_switching_sections_pauses_their_clocks(bank, tick, present):
    t = publish(bank, timed_test(bank))
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    aid = paper["attempt_id"]
    deadline = paper["deadline_at"]
    assert paper["section_minutes"] == [10, 10, 10] and paper["current_section"] == 0
    assert paper["section_left_seconds"] == [600, 600, 600]
    assert [q["type"] for q in paper["questions"]] == ["MCQ"]  # only the open section is served
    mcq = paper["questions"][0]["id"]
    assert s.put(f"/api/v1/attempts/{aid}/answers", json=ans(mcq, 1, selected=[0])).json()["saved"] == 1

    # 4 minutes in, jump to the third section: the first keeps its 6 minutes.
    tick.advance(minutes=4)
    paper = s.post(f"/api/v1/attempts/{aid}/section", json={"to": 2, "answers": []}).json()
    assert paper["current_section"] == 2 and [q["type"] for q in paper["questions"]] == ["NAT"]
    assert paper["section_left_seconds"] == [360, 600, 600]
    assert paper["deadline_at"] == deadline  # the whole test still ends at the same time
    nat = paper["questions"][0]["id"]
    # Saves for the section just left are accepted for a minute (still on their way), then refused.
    assert s.put(f"/api/v1/attempts/{aid}/answers", json=ans(mcq, 2, selected=[1])).json()["saved"] == 1
    tick.advance(minutes=3)
    r = s.put(f"/api/v1/attempts/{aid}/answers", json=ans(mcq, 3, selected=[0])).json()
    assert r["saved"] == 0 and r["ignored"] == 1 and r["section_left_seconds"] == [360, 600, 420]
    assert s.put(f"/api/v1/attempts/{aid}/answers", json=ans(nat, 4, nat_value="2.5")).json()["saved"] == 1

    # Back to the first section: its clock runs again from 6 minutes, the third keeps 7.
    paper = s.post(f"/api/v1/attempts/{aid}/section", json={"to": 0, "answers": []}).json()
    assert paper["current_section"] == 0 and paper["section_left_seconds"] == [360, 600, 420]
    assert paper["responses"][0]["selected"] == [1]
    # It runs out after 6 minutes: the next section with time (the second) opens by itself.
    tick.advance(minutes=6, seconds=5)
    paper = s.get(f"/api/v1/attempts/{aid}").json()
    assert paper["current_section"] == 1 and paper["section_left_seconds"] == [0, 595, 420]
    # A section whose time is used up cannot be opened again.
    r = s.post(f"/api/v1/attempts/{aid}/section", json={"to": 0, "answers": []})
    assert r.status_code == 409 and "used up" in r.json()["detail"]
    assert s.post(f"/api/v1/attempts/{aid}/section", json={"to": 7, "answers": []}).status_code == 422
    msq = paper["questions"][0]["id"]
    # Switching carries the open section's answers with it.
    paper = s.post(f"/api/v1/attempts/{aid}/section",
                   json={"to": 2, **ans(msq, 5, selected=[0, 2])}).json()
    assert paper["current_section"] == 2
    result = s.post(f"/api/v1/attempts/{aid}/submit", json={"answers": []}).json()
    # MCQ answered B (wrong, GATE scheme -1/3), MSQ right (2), NAT right (2).
    assert result["status"] == "submitted"
    assert Decimal(result["score"]) == Decimal("3.6667")


def test_old_attempts_keep_their_closed_sections(bank, tick, db, present):
    """Attempts started before switching existed ({"starts": [...]}) keep earlier sections closed."""
    t = publish(bank, timed_test(bank))
    s = student(bank, STUDENTS[2])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    aid = paper["attempt_id"]
    a = db.get(Attempt, uuid.UUID(aid))
    a.section_progress = {"starts": [paper["started_at"], paper["server_time"]]}  # moved on at once
    db.commit()
    tick.advance(minutes=2)
    paper = s.get(f"/api/v1/attempts/{aid}").json()
    assert paper["current_section"] == 1 and paper["section_left_seconds"] == [0, 480, 600]
    assert s.post(f"/api/v1/attempts/{aid}/section", json={"to": 0, "answers": []}).status_code == 409
    assert s.post(f"/api/v1/attempts/{aid}/section", json={"to": 2, "answers": []}).json()["current_section"] == 2


def test_unanswered_sections_run_out_and_the_test_submits(bank, tick, present):
    t = publish(bank, timed_test(bank))
    s = student(bank, STUDENTS[1])
    aid = s.post(f"/api/v1/tests/{t['slug']}/start").json()["attempt_id"]
    tick.advance(minutes=25)
    assert s.get(f"/api/v1/attempts/{aid}").json()["current_section"] == 2
    tick.advance(minutes=6, seconds=30)
    r = s.put(f"/api/v1/attempts/{aid}/answers", json={"answers": []})
    assert r.status_code == 409
    assert s.get(f"/api/v1/attempts/{aid}/result").json()["status"] == "auto_submitted"


# ---------------- pausing ----------------

def test_pause_stops_the_clock_and_resume_moves_the_deadline(bank, tick, present):
    from datetime import datetime, timedelta
    t = publish(bank, timed_test(bank))
    s = student(bank, STUDENTS[1])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    aid, deadline = paper["attempt_id"], datetime.fromisoformat(paper["deadline_at"])
    assert paper["paused"] is False and paper["exam_code"] == "GATE_AG" and paper["pauses_left"] is None
    mcq = paper["questions"][0]["id"]

    tick.advance(minutes=2)
    paper = s.post(f"/api/v1/attempts/{aid}/pause", json=ans(mcq, 1, selected=[0])).json()
    assert paper["paused"] is True and paper["responses"][0]["selected"] == [0]  # answers sent with the pause kept
    assert paper["pauses_left"] is None  # no limit
    assert paper["section_left_seconds"] == [480, 600, 600]
    # A whole day later: nothing ran out, nothing can be saved until resumed.
    tick.advance(hours=24)
    paper = s.get(f"/api/v1/attempts/{aid}").json()
    assert paper["status"] == "in_progress" and paper["section_left_seconds"] == [480, 600, 600]
    stopped = datetime.fromisoformat(paper["deadline_at"]) - datetime.fromisoformat(paper["paused_at"])
    assert stopped == timedelta(minutes=28)  # what the paused screen shows, a day later
    assert s.put(f"/api/v1/attempts/{aid}/answers", json=ans(mcq, 2, selected=[1])).status_code == 423
    assert s.post(f"/api/v1/attempts/{aid}/section", json={"to": 1, "answers": []}).status_code == 423
    assert s.post(f"/api/v1/attempts/{aid}/pause", json={"answers": []}).json()["paused"] is True  # harmless

    paper = s.post(f"/api/v1/attempts/{aid}/resume").json()
    assert paper["paused"] is False and paper["section_left_seconds"] == [480, 600, 600]
    assert datetime.fromisoformat(paper["deadline_at"]) == deadline + timedelta(hours=24)
    tick.advance(minutes=1)
    assert s.put(f"/api/v1/attempts/{aid}/answers", json=ans(mcq, 3, selected=[1])).json()["saved"] == 1
    assert s.get(f"/api/v1/attempts/{aid}").json()["section_left_seconds"] == [420, 600, 600]

    result = s.post(f"/api/v1/attempts/{aid}/submit", json={"answers": []}).json()
    assert result["status"] == "submitted"
    assert result["time_taken_seconds"] == 180  # 3 minutes of work; the paused day is not counted


def test_a_paused_test_is_not_submitted_when_its_time_would_have_run_out(bank, tick):
    from app.mocktests import engine
    t = publish(bank, timed_test(bank))
    s = student(bank, STUDENTS[2])
    aid = s.post(f"/api/v1/tests/{t['slug']}/start").json()["attempt_id"]
    s.post(f"/api/v1/attempts/{aid}/pause", json={"answers": []})
    tick.advance(hours=3)
    db = bank["db"]
    assert engine.finalize_expired(db) == 0
    assert db.get(Attempt, uuid.UUID(aid)).status.value == "in_progress"
    # Submitting from the paused screen works and ends the pause.
    assert s.post(f"/api/v1/attempts/{aid}/submit", json={"answers": []}).json()["status"] == "submitted"


def test_a_test_can_be_paused_any_number_of_times(bank, tick):
    t = publish(bank, timed_test(bank))
    s = student(bank, STUDENTS[0])
    aid = s.post(f"/api/v1/tests/{t['slug']}/start").json()["attempt_id"]
    for _ in range(6):
        paper = s.post(f"/api/v1/attempts/{aid}/pause", json={"answers": []}).json()
        assert paper["paused"] is True and paper["pauses_left"] is None
        tick.advance(hours=5)
        assert s.post(f"/api/v1/attempts/{aid}/resume").json()["paused"] is False


def test_a_pause_limit_can_be_set(bank, tick, monkeypatch):
    monkeypatch.setattr("app.mocktests.engine.MAX_PAUSES", 2)
    t = publish(bank, timed_test(bank))
    s = student(bank, STUDENTS[0])
    aid = s.post(f"/api/v1/tests/{t['slug']}/start").json()["attempt_id"]
    for left in (1, 0):
        tick.advance(minutes=1)
        assert s.post(f"/api/v1/attempts/{aid}/pause", json={"answers": []}).json()["pauses_left"] == left
        tick.advance(minutes=5)
        s.post(f"/api/v1/attempts/{aid}/resume")
    r = s.post(f"/api/v1/attempts/{aid}/pause", json={"answers": []})
    assert r.status_code == 409 and "pauses" in r.json()["detail"]
    assert s.get(f"/api/v1/attempts/{aid}").json()["paused"] is False  # the test keeps running
