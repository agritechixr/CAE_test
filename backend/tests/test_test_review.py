"""Admin test review: see every question with its answer and stats, fix it, drop it or give it as a bonus."""
from decimal import Decimal

from tests.test_mock_tests import STUDENTS, answers, bank, build_test, publish, student, tick  # noqa: F401  (fixtures)
from tests.test_questions import admin  # noqa: F401  (fixture)


def _taken(bank, mcq=None, who=0):
    """A published test that one student has finished; returns (test id, student client, attempt id)."""
    tid = build_test(bank)
    publish(bank, tid)
    slug = bank["client"].get(f"/api/v1/admin/tests/{tid}").json()["slug"]
    s = student(bank, STUDENTS[who])
    paper = s.post(f"/api/v1/tests/{slug}/start").json()
    r = s.post(f"/api/v1/attempts/{paper['attempt_id']}/submit", json=answers(paper, mcq=mcq, msq=[0, 2], nat="2.5"))
    assert r.status_code == 200, r.text
    return tid, s, paper


def _result(s, attempt_id):
    return s.get(f"/api/v1/attempts/{attempt_id}/result").json()


def _mcq_item(review):
    return next(q for q in review["questions"] if q["type"] == "MCQ")


def test_review_lists_questions_with_answers_stats_and_reports(bank, tick):
    c = bank["client"]
    tid, s, paper = _taken(bank, mcq=[1])  # wrong: A is correct
    mcq_id = next(q["id"] for q in paper["questions"] if q["type"] == "MCQ")
    s.post(f"/api/v1/attempts/{paper['attempt_id']}/questions/{mcq_id}/report",
           json={"reason": "wrong_answer", "comment": "B looks right"})
    r = c.get(f"/api/v1/admin/tests/{tid}/review")
    assert r.status_code == 200, r.text
    review = r.json()
    assert review["stats"]["finished_attempts"] == 1 and review["stats"]["students"] == 1
    assert review["stats"]["questions"] == 3 and review["stats"]["open_reports"] == 1
    item = _mcq_item(review)
    assert item["number"] == 1 and item["options"][0]["is_correct"] and not item["options"][1]["is_correct"]
    assert item["answered"] == 1 and item["correct"] == 0 and item["correct_rate"] == 0
    assert item["open_reports"] == 1 and item["reports"][0]["comment"] == "B looks right"
    assert item["bank_differs"] is False
    assert s.get(f"/api/v1/admin/tests/{tid}/review").status_code == 403


def test_fix_from_review_corrects_the_key_and_remarks(bank, tick):
    c = bank["client"]
    tid, s, paper = _taken(bank, mcq=[1])
    before = Decimal(_result(s, paper["attempt_id"])["score"])
    item = _mcq_item(c.get(f"/api/v1/admin/tests/{tid}/review").json())
    options = [{"content": o["content"], "is_correct": o["position"] == 1} for o in item["options"]]
    r = c.post(f"/api/v1/admin/tests/{tid}/questions/{item['id']}/fix",
               json={"options": options, "solution": "Seed drill.\n\n![working](/api/v1/media/x.png)"})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["question_status"] == "published" and out["attempts_remarked"] == 1
    assert before < 4 and Decimal(_result(s, paper["attempt_id"])["score"]) == 5  # the −⅓ became +1
    item = _mcq_item(c.get(f"/api/v1/admin/tests/{tid}/review").json())
    assert item["options"][1]["is_correct"] and item["solution"].startswith("Seed drill.")
    assert item["correct"] == 1
    # The number of options cannot change: answers are stored by position.
    r = c.post(f"/api/v1/admin/tests/{tid}/questions/{item['id']}/fix", json={"options": options[:3]})
    assert r.status_code == 422


def test_drop_takes_the_question_out_of_paper_and_marks_then_restore(bank, tick):
    c = bank["client"]
    tid, s, paper = _taken(bank, mcq=[1])
    res = _result(s, paper["attempt_id"])
    assert Decimal(res["max_score"]) == 5
    item = _mcq_item(c.get(f"/api/v1/admin/tests/{tid}/review").json())
    url = f"/api/v1/admin/tests/{tid}/questions/{item['id']}/remove"
    r = c.post(url, json={"mode": "drop", "note": "Two correct options."})
    assert r.status_code == 200 and r.json()["attempts_remarked"] == 1
    res = _result(s, paper["attempt_id"])
    assert Decimal(res["max_score"]) == 4 and Decimal(res["score"]) == 4  # the −⅓ is gone
    review = c.get(f"/api/v1/admin/tests/{tid}/review").json()
    assert review["stats"]["questions"] == 2 and review["stats"]["dropped"] == 1
    assert _mcq_item(review)["number"] is None and _mcq_item(review)["removal"] == "drop"
    # A new student does not see it.
    other = student(bank, STUDENTS[1])
    new = other.post(f"/api/v1/tests/{review['slug']}/start").json()
    assert [q["type"] for q in new["questions"]] == ["MSQ", "NAT"]
    # A late save for the dropped question is ignored, not refused.
    late = other.put(f"/api/v1/attempts/{new['attempt_id']}/answers", json={"answers": [
        {"question_id": item["id"], "selected": [0], "seq": 1, "time_spent_seconds": 5}]})
    assert late.status_code == 200 and late.json()["ignored"] == 1
    assert c.post(url, json={"mode": "restore"}).status_code == 200
    assert Decimal(_result(s, paper["attempt_id"])["max_score"]) == 5


def test_bonus_gives_everyone_full_marks(bank, tick):
    c = bank["client"]
    tid, s, paper = _taken(bank, mcq=None)  # left the MCQ blank
    before = Decimal(_result(s, paper["attempt_id"])["score"])
    item = _mcq_item(c.get(f"/api/v1/admin/tests/{tid}/review").json())
    r = c.post(f"/api/v1/admin/tests/{tid}/questions/{item['id']}/remove", json={"mode": "bonus"})
    assert r.status_code == 200, r.text
    res = _result(s, paper["attempt_id"])
    assert Decimal(res["score"]) == before + 1 and Decimal(res["max_score"]) == 5
    assert [q["bonus"] for q in res["questions"]] == [True, False, False]


def test_draft_test_drop_removes_the_question(bank, tick):
    c = bank["client"]
    tid = build_test(bank)
    item = _mcq_item(c.get(f"/api/v1/admin/tests/{tid}/review").json())
    url = f"/api/v1/admin/tests/{tid}/questions/{item['id']}/remove"
    assert c.post(url, json={"mode": "bonus"}).status_code == 409
    r = c.post(url, json={"mode": "drop"})
    assert r.status_code == 200 and r.json()["removed"] is True
    assert len(c.get(f"/api/v1/admin/tests/{tid}/review").json()["questions"]) == 2
    assert c.post(url, json={"mode": "nope"}).status_code == 422
