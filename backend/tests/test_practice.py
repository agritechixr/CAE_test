"""Saved questions (bookmarks), the free daily quiz and the admin's daily summary email."""
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import MockTestQuestion
from app import summary
from tests.test_mock_tests import (  # noqa: F401  (fixtures)
    STUDENTS, admin, bank, build_test, publish, publish_question, student, take, tick,
)


# ---------------- saved questions ----------------

def test_students_save_questions_from_their_own_released_results(bank, tick):
    t = publish(bank, build_test(bank, answer_key_release_at=(tick.now + timedelta(hours=1)).isoformat()))
    s = student(bank, STUDENTS[0])
    r = take(s, t["slug"], mcq=[1])
    aid = r["attempt_id"]
    paper_q = bank["db"].scalar(select(MockTestQuestion.id).where(MockTestQuestion.mock_test_id == t["id"]))
    assert s.put(f"/api/v1/attempts/{aid}/questions/{paper_q}/saved").status_code == 409  # answers not out yet

    tick.advance(hours=1)
    mq = s.get(f"/api/v1/attempts/{aid}/result").json()["questions"][0]["id"]
    assert s.put(f"/api/v1/attempts/{aid}/questions/{mq}/saved").status_code == 204
    assert s.put(f"/api/v1/attempts/{aid}/questions/{mq}/saved").status_code == 204  # twice is harmless
    assert s.get(f"/api/v1/attempts/{aid}/saved").json() == [mq]

    page = s.get("/api/v1/me/saved").json()
    assert page["total"] == 1
    item = page["items"][0]
    assert item["correct_positions"] == [0] and item["solution"] and item["test_title"] == "Farm machinery practice"
    assert sum(page["subjects"].values()) == 1
    assert s.get("/api/v1/me/saved", params={"subject": "No such subject"}).json()["total"] == 0

    # Someone else cannot save from, or see, this student's attempt or list.
    other = student(bank, STUDENTS[1])
    assert other.put(f"/api/v1/attempts/{aid}/questions/{mq}/saved").status_code == 404
    assert other.get("/api/v1/me/saved").json()["total"] == 0
    assert other.delete(f"/api/v1/me/saved/{item['id']}").status_code == 404
    assert TestClient(app).get("/api/v1/me/saved").status_code == 401

    assert s.delete(f"/api/v1/attempts/{aid}/questions/{mq}/saved").status_code == 204
    assert s.get("/api/v1/me/saved").json()["total"] == 0


# ---------------- daily quiz ----------------

def _pyqs(admin, n, **changes):
    return [publish_question(admin, stem=f"Old paper question {i}?", source="previous_year", pyq_exam_code="GATE_AG",
                             pyq_year=2020, pyq_reference=f"Q.{i}", solution="Because of the reason.", **changes)
            for i in range(n)]


def test_daily_quiz_is_the_same_all_day_hides_answers_and_checks_them(admin, tick):
    _pyqs(admin, 8)
    publish_question(admin, stem="Not from a past paper?", solution="x")  # never in the quiz
    visitor = TestClient(app)
    quiz = visitor.get("/api/v1/daily-quiz").json()
    assert len(quiz["questions"]) == 5
    assert all(q["stem"].startswith("Old paper question") and q["exam"] == "GATE AG 2020" for q in quiz["questions"])
    assert "is_correct" not in str(quiz) and "solution" not in str(quiz)
    tick.advance(hours=3)
    assert visitor.get("/api/v1/daily-quiz").json() == quiz  # same day, same questions

    ids = [q["id"] for q in quiz["questions"]]
    res = visitor.post("/api/v1/daily-quiz/answers",
                       json={"date": quiz["date"], "answers": {ids[0]: 0, ids[1]: 1}}).json()
    assert res["total"] == 5 and res["score"] == 1  # the test bank's MCQs have option A correct
    assert res["answers"][0]["correct"] and not res["answers"][1]["correct"] and res["answers"][2]["chosen"] is None
    assert res["answers"][0]["solution"] == "Because of the reason."

    # Earlier days are kept on the quiz page for a week, then dropped.
    tick.advance(days=3)
    days = visitor.get("/api/v1/daily-quiz/days").json()
    assert len(days) == 8 and days[3] == quiz["date"]
    assert visitor.get("/api/v1/daily-quiz", params={"date": quiz["date"]}).json() == quiz
    assert visitor.post("/api/v1/daily-quiz/answers", json={"date": quiz["date"], "answers": {}}).status_code == 200
    tick.advance(days=5)
    assert visitor.get("/api/v1/daily-quiz", params={"date": quiz["date"]}).status_code == 404
    assert visitor.post("/api/v1/daily-quiz/answers", json={"date": quiz["date"], "answers": {}}).status_code == 409


# ---------------- daily summary ----------------

def test_daily_summary_counts_the_last_day_and_lists_what_is_waiting(bank, tick):
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    take(s, t["slug"], mcq=[0])
    s.post("/api/v1/contact", json={"name": "Asha", "phone": "9876543210", "email": "asha@example.com",
                                    "message": "Please add more RPSC tests."})
    result = summary.collect(bank["db"], bank["env"]["store"], now=tick.now + timedelta(minutes=5))
    assert result.tests_started == 1 and result.tests_finished == 1
    assert result.new_messages == 1 and result.open_messages == 1
    assert ("1 message(s) to answer", "/admin/messages") in summary.to_do(result)
    text = dict(summary.lines(result))
    assert text["Tests started / finished"] == "1 / 1"
    assert result.signups and text["New students"].startswith(f"{len(result.signups)}: ")
    assert summary.message(bank["env"]["settings"], result) is None  # no mail server set up in tests
