"""Week 8: test submission and recovery. What happens when a student's browser, network or
device fails during a test, or two tabs fight over the same attempt."""
from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app
from tests.test_mock_tests import STUDENTS, answers, bank, build_test, present, publish, student, tick  # noqa: F401
from tests.test_questions import admin  # noqa: F401


def test_browser_crash_resume_keeps_answers_and_clock(bank, tick):
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    s.put(f"/api/v1/attempts/{paper['attempt_id']}/answers", json=answers(paper, seq=1, mcq=[0], nat="2.5"))
    tick.advance(minutes=10)
    # The browser crashes; the student opens the test again (same login cookie).
    again = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    assert again["attempt_id"] == paper["attempt_id"]  # no second attempt
    assert again["deadline_at"] == paper["deadline_at"]  # the clock did not restart
    restored = {r["question_id"]: r for r in again["responses"]}
    assert len(restored) == 2


def test_new_device_after_login_sees_the_same_attempt(bank, tick):
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    s.put(f"/api/v1/attempts/{paper['attempt_id']}/answers", json=answers(paper, seq=1, msq=[0, 2]))
    # Phone battery dies: the student logs in on a laptop.
    laptop = TestClient(app)
    laptop.cookies.update(s.cookies)
    card = next(c for c in laptop.get("/api/v1/tests").json() if c["slug"] == t["slug"])
    assert card["in_progress_attempt"] == paper["attempt_id"]
    resumed = laptop.get(f"/api/v1/attempts/{paper['attempt_id']}").json()
    assert resumed["responses"][0]["selected"] == [0, 2]


def test_offline_answers_sent_on_reconnect_with_final_submit(bank, tick):
    """The exam page keeps unsent answers on the device and sends them all with Submit."""
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    s.put(f"/api/v1/attempts/{paper['attempt_id']}/answers", json=answers(paper, seq=1, mcq=[1]))  # wrong
    tick.advance(minutes=20)  # offline: student changes the MCQ and answers the rest
    final = answers(paper, seq=7, mcq=[0], msq=[0, 2], nat="2.5")
    r = s.post(f"/api/v1/attempts/{paper['attempt_id']}/submit", json=final)
    assert r.status_code == 200 and Decimal(r.json()["score"]) == 5


def test_submit_retry_after_lost_response(bank, tick):
    """The submit reached the server but the reply was lost: the retry must not fail or re-mark."""
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    url = f"/api/v1/attempts/{paper['attempt_id']}/submit"
    first = s.post(url, json=answers(paper, seq=1, mcq=[0]))
    retry = s.post(url, json=answers(paper, seq=1, mcq=[0]))
    assert first.status_code == retry.status_code == 200
    assert first.json()["score"] == retry.json()["score"]
    assert s.get(f"/api/v1/attempts/{paper['attempt_id']}/result").json()["status"] == "submitted"


def test_two_tabs_newest_answer_wins(bank, tick):
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    url = f"/api/v1/attempts/{paper['attempt_id']}/answers"
    s.put(url, json=answers(paper, seq=4, mcq=[3]))  # tab B (newer)
    s.put(url, json=answers(paper, seq=2, mcq=[1]))  # tab A's delayed save arrives later
    saved = s.get(f"/api/v1/attempts/{paper['attempt_id']}").json()["responses"]
    assert saved[0]["selected"] == [3]


def test_submit_after_grace_keeps_only_saved_answers(bank, tick, present):
    """Network down until well after time is up: answers saved before the deadline count, later ones do not."""
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    s.put(f"/api/v1/attempts/{paper['attempt_id']}/answers", json=answers(paper, seq=1, mcq=[0]))
    tick.advance(minutes=45)
    r = s.post(f"/api/v1/attempts/{paper['attempt_id']}/submit", json=answers(paper, seq=2, nat="2.5"))
    assert r.status_code == 200
    result = s.get(f"/api/v1/attempts/{paper['attempt_id']}/result").json()
    assert result["status"] == "auto_submitted" and Decimal(result["score"]) == 1


def on_page(s, tick, paper, minutes):
    """The student stays on the test page: it saves (here once a minute) as it does every few seconds."""
    for _ in range(minutes):
        tick.advance(minutes=1)
        assert s.put(f"/api/v1/attempts/{paper['attempt_id']}/answers", json={"answers": []}).status_code == 200


def test_a_test_left_open_is_paused_not_submitted(bank, tick):
    """The student closed the tab mid-test: it waits, paused with the time they had, and is offered to resume."""
    t = publish(bank, build_test(bank))  # 30 minutes
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    aid = paper["attempt_id"]
    on_page(s, tick, paper, 10)
    assert s.put(f"/api/v1/attempts/{aid}/answers", json=answers(paper, mcq=[0])).status_code == 200
    tick.advance(hours=5)  # gone; the time ran out long ago
    [u] = s.get("/api/v1/attempts/unfinished").json()
    assert u["attempt_id"] == aid and u["paused"] is True and u["answered"] == 1 and u["question_count"] == 3
    assert u["seconds_left"] == 20 * 60  # paused from the last save
    assert s.get(f"/api/v1/attempts/unfinished?exam={u['exam_code']}").json()[0]["attempt_id"] == aid
    assert s.get("/api/v1/attempts/unfinished?exam=NOPE").json() == []
    # A save from a page left open meets the pause; the paper shows it paused.
    assert s.put(f"/api/v1/attempts/{aid}/answers", json=answers(paper, seq=2, mcq=[1])).status_code == 423
    assert s.get(f"/api/v1/attempts/{aid}").json()["paused_at"] is not None
    assert s.post(f"/api/v1/attempts/{aid}/resume").status_code == 200
    assert s.put(f"/api/v1/attempts/{aid}/answers", json=answers(paper, seq=3, mcq=[1])).status_code == 200
    [u] = s.get("/api/v1/attempts/unfinished").json()
    assert u["paused"] is False and u["seconds_left"] == 20 * 60


def test_time_up_submit_after_being_away_pauses(bank, tick):
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    aid = paper["attempt_id"]
    on_page(s, tick, paper, 5)
    s.put(f"/api/v1/attempts/{aid}/answers", json=answers(paper, mcq=[0]))
    tick.advance(minutes=40)  # the laptop slept; on waking the page sends its time-up submit
    r = s.post(f"/api/v1/attempts/{aid}/submit", json=answers(paper, seq=2, mcq=[0]))
    assert r.status_code == 423
    assert s.get("/api/v1/attempts/unfinished").json()[0]["seconds_left"] == 25 * 60


def test_a_student_there_to_the_end_is_still_submitted(bank, tick):
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    aid = paper["attempt_id"]
    on_page(s, tick, paper, 29)
    s.put(f"/api/v1/attempts/{aid}/answers", json=answers(paper, mcq=[0]))
    tick.advance(minutes=10)
    assert s.get("/api/v1/attempts/unfinished").json() == []
    assert s.get(f"/api/v1/attempts/{aid}/result").json()["status"] == "auto_submitted"
