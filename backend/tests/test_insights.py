"""Difficulty from students' answers, the topper comparison, student reviews and phone notifications."""
from decimal import Decimal

import pytest
from sqlalchemy import select

from app import push
from app.mocktests import difficulty
from app.models import PushMessage, PushSubscription, QuestionStat
from tests.test_mock_tests import STUDENTS, bank, build_test, publish, student, take, tick  # noqa: F401
from tests.test_questions import admin  # noqa: F401


def test_difficulty_score_weights_wrong_skipped_and_slow():
    assert difficulty.score_of(0, 0, 0, 0, 60) is None
    easy = difficulty.score_of(10, 10, 10, 300, 600)  # all right, half the allowed time (totals over 10 students)
    assert easy == pytest.approx(0.3 * 0.25)
    hard = difficulty.score_of(10, 4, 1, 12000, 600)  # mostly skipped, mostly wrong, slow
    assert hard == pytest.approx(0.5 * 0.75 + 0.2 * 0.6 + 0.3 * 1.0)
    assert difficulty.level_of(easy, 10) == "easy" and difficulty.level_of(hard, 10) == "hard"
    assert difficulty.level_of(0.45, 10) == "medium"
    assert difficulty.level_of(hard, difficulty.MIN_SEEN - 1) is None  # too few students: not measured yet


def test_result_shows_difficulty_and_the_topper_question_by_question(bank, tick, monkeypatch):  # noqa: F811
    monkeypatch.setattr(difficulty, "MIN_SEEN", 1)
    t = publish(bank, build_test(bank))
    ravi, meena, arjun = (student(bank, d) for d in STUDENTS)
    best = take(ravi, t["slug"], mcq=[0], msq=[0, 2], nat="2.5")
    take(meena, t["slug"], mcq=[0], msq=[1])
    low = take(arjun, t["slug"], mcq=[0])
    stats = bank["db"].scalars(select(QuestionStat)).all()
    # Questions nobody opened are not counted as seen: the MCQ by 3, the MSQ by 2, the NAT by 1.
    assert sorted(s.seen for s in stats) == [1, 2, 3]
    assert next(s for s in stats if s.seen == 3).level == "easy"  # everyone right, quickly

    r = arjun.get(f"/api/v1/attempts/{low['attempt_id']}/result").json()
    assert r["topper_is_me"] is False
    assert {b["name"] for b in r["difficulty"]} <= {"easy", "medium", "hard"}
    q_nat = next(q for q in r["questions"] if q["type"] == "NAT")
    assert q_nat["difficulty_source"] == "students"
    assert q_nat["topper_outcome"] == "correct" and q_nat["topper_nat_value"] in ("2.5", Decimal("2.5"), 2.5)
    mine = ravi.get(f"/api/v1/attempts/{best['attempt_id']}/result").json()
    assert mine["topper_is_me"] is True
    assert q_nat["topper_time_seconds"] == next(q for q in mine["questions"] if q["type"] == "NAT")["time_spent_seconds"]


def test_generate_takes_a_difficulty_mix(bank):  # noqa: F811
    c = bank["client"]
    bad = c.post("/api/v1/admin/tests/generate", json={"exam_code": "GATE_AG", "kind": "subject_wise",
                 "subject_code": "FARM_MACHINERY", "difficulty_mix": {"easy": 50, "hard": 40}})
    assert bad.status_code == 422
    bad = c.post("/api/v1/admin/tests/generate", json={"exam_code": "GATE_AG", "kind": "subject_wise",
                 "subject_code": "FARM_MACHINERY", "difficulty_mix": {"easy": 50, "tricky": 50}})
    assert bad.status_code == 422
    r = c.post("/api/v1/admin/tests/generate", json={"exam_code": "GATE_AG", "kind": "subject_wise",
               "subject_code": "FARM_MACHINERY", "question_count": 3, "seed": 1,
               "difficulty_mix": {"easy": 30, "medium": 40, "hard": 30}})
    assert r.status_code == 201, r.text
    assert r.json()["question_count"] == 3  # short of some level: filled from the others, with a warning


def test_reviews_need_a_finished_test_and_admin_approval(bank, tick):  # noqa: F811
    t = publish(bank, build_test(bank))
    ravi = student(bank, STUDENTS[0])
    body = {"rating": 5, "text": "The explanations after each test helped me find my weak topics."}
    assert ravi.get("/api/v1/me/review").json()["can_review"] is False
    assert ravi.put("/api/v1/me/review", json=body).status_code == 403
    take(ravi, t["slug"], mcq=[0])
    assert ravi.put("/api/v1/me/review", json={"rating": 6, "text": body["text"]}).status_code == 422
    assert ravi.put("/api/v1/me/review", json={"rating": 4, "text": "too short"}).status_code == 422
    mine = ravi.put("/api/v1/me/review", json=body).json()
    assert mine["review"]["status"] == "pending" and mine["review"]["name"] == "Ravi K."
    assert ravi.get("/api/v1/reviews").json() == []  # nothing shows before approval

    c = bank["client"]
    assert ravi.get("/api/v1/admin/reviews").status_code == 403
    page = c.get("/api/v1/admin/reviews").json()
    assert page["counts"]["pending"] == 1
    rid = page["items"][0]["id"]
    assert c.patch(f"/api/v1/admin/reviews/{rid}", json={"status": "approved"}).json()["status"] == "approved"
    shown = ravi.get("/api/v1/reviews").json()
    assert [(r["name"], r["rating"], r["tests_taken"]) for r in shown] == [("Ravi K.", 5, 1)]
    assert "email" not in shown[0] and "user_id" not in shown[0]
    # Editing an approved review sends it back for checking.
    ravi.put("/api/v1/me/review", json={**body, "rating": 3})
    assert ravi.get("/api/v1/reviews").json() == []


def test_notifications_queue_full_mocks_and_approved_notices(bank, tick):  # noqa: F811
    c, db = bank["client"], bank["db"]
    assert c.get("/api/v1/push/key").status_code == 200
    sub = {"endpoint": "https://push.example.com/abc123", "keys": {"p256dh": "B" * 40, "auth": "a" * 16}}
    assert c.post("/api/v1/push/subscribe", json=sub).json() == {"subscribed": True}
    assert c.post("/api/v1/push/subscribe", json=sub).status_code == 200  # again: no duplicate
    assert c.post("/api/v1/push/subscribe", json={**sub, "endpoint": "http://evil.example/x"}).status_code == 422
    assert len(db.scalars(select(PushSubscription)).all()) == 1

    publish(bank, build_test(bank, title="Mock 1"))
    publish(bank, build_test(bank, title="Mock 2"))
    publish(bank, build_test(bank, title="Chapter", kind="topic_wise", subject_code=bank["subject"].code,
                             topic_id=bank["topic"].id))  # chapter tests are not announced
    n = c.post("/api/v1/admin/notices", json={"title": "GATE 2027 registration opens", "exam_code": "GATE_AG",
                                              "url": "https://gate.example.org/notice.pdf"})
    assert n.status_code == 201, n.text
    queued = db.scalars(select(PushMessage)).all()
    assert sorted((m.kind, m.title) for m in queued) == [
        ("notice", "GATE 2027 registration opens"), ("test", "Mock 1"), ("test", "Mock 2")]
    payloads = push._payloads(db, queued)
    assert any(p["title"] == "2 new tests for GATE AG" or p["title"].startswith("2 new tests") for _, p in payloads)
    assert any(p["title"] == "GATE 2027 registration opens" for _, p in payloads)

    assert c.post("/api/v1/push/unsubscribe", json={"endpoint": sub["endpoint"]}).json() == {"subscribed": False}
    assert db.scalars(select(PushSubscription)).all() == []


def test_a_test_opening_later_is_announced_when_it_opens(bank, tick):  # noqa: F811
    from datetime import timedelta

    from app.core import clock
    from app.models import MockTest
    db = bank["db"]
    later = (clock.now() + timedelta(days=7)).isoformat()
    publish(bank, build_test(bank, title="Mock opening next week", release_at=later))
    assert db.scalars(select(PushMessage)).all() == []  # not open yet: nothing queued at publishing
    assert push.queue_opened(db) == 0
    test = db.scalar(select(MockTest).where(MockTest.title == "Mock opening next week"))
    test.release_at = clock.now() - timedelta(minutes=5)  # the opening time has come
    db.commit()
    assert push.queue_opened(db) == 1
    assert [(m.kind, m.title) for m in db.scalars(select(PushMessage))] == [("test", "Mock opening next week")]
    assert push.queue_opened(db) == 0  # once only
