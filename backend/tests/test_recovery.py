"""Week 8: test submission and recovery. What happens when a student's browser, network or
device fails during a test, or two tabs fight over the same attempt."""
from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app
from tests.test_mock_tests import STUDENTS, answers, bank, build_test, publish, student, tick  # noqa: F401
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


def test_submit_after_grace_keeps_only_saved_answers(bank, tick):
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
