"""Admin tools: the Check questions screen (mark checked, fix from the bank) and admins opening any test."""
from decimal import Decimal

from tests.test_mock_tests import STUDENTS, answers, bank, build_test, publish, student, tick  # noqa: F401  (fixtures)
from tests.test_questions import admin  # noqa: F401  (fixture)

URL = "/api/v1/admin/questions"


def test_mark_checked_filter_and_count(bank):
    c = bank["client"]
    page = c.get(URL, params={"checked": "false", "sort": "code"}).json()
    assert page["total"] == 3 and page["checked"] == 0 and page["matching"] == 3
    pid = bank["mcq"]["public_id"]
    r = c.post(f"{URL}/{pid}/check", json={"checked": True})
    assert r.status_code == 200 and r.json()["checked_at"]
    assert c.get(URL, params={"checked": "true"}).json()["total"] == 1
    page = c.get(URL, params={"checked": "false"}).json()
    assert page["total"] == 2 and page["checked"] == 1 and page["matching"] == 3
    # Editing it anywhere else means it needs checking again.
    q = c.get(f"{URL}/{pid}").json()
    body = {k: q[k] for k in ("type", "stem", "solution", "difficulty", "is_numerical", "default_marks", "subject_id",
                              "topic_id", "exam_codes", "source", "nat_answer_min", "nat_answer_max", "nat_unit")}
    body["options"] = [{"content": o["content"], "is_correct": o["is_correct"]} for o in q["options"]]
    body["stem"] += " (edited)"
    r = c.put(f"{URL}/{pid}", json=body)
    assert r.status_code == 200, r.text
    assert r.json()["checked_at"] is None
    assert c.post(f"{URL}/{pid}/check", json={"checked": False}).status_code == 200


def test_search_by_question_code(bank):
    c = bank["client"]
    code = bank["mcq"]["code"]
    items = c.get(URL, params={"q": code.lower()}).json()["items"]
    assert [i["code"] for i in items] == [code]


def test_fix_from_bank_updates_tests_remarks_and_counts_as_checked(bank, tick):
    c = bank["client"]
    tid = build_test(bank)
    publish(bank, tid)
    slug = c.get(f"/api/v1/admin/tests/{tid}").json()["slug"]
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{slug}/start").json()
    s.post(f"/api/v1/attempts/{paper['attempt_id']}/submit", json=answers(paper, mcq=[1], msq=[0, 2], nat="2.5"))
    pid = bank["mcq"]["public_id"]
    q = c.get(f"{URL}/{pid}").json()
    options = [{"content": o["content"], "is_correct": o["position"] == 1} for o in q["options"]]
    r = c.post(f"{URL}/{pid}/fix", json={"options": options, "solution": "B is right.\n\n![s](/api/v1/media/x.png)"})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["question_status"] == "published" and out["attempts_remarked"] == 1 and out["tests_updated"]
    result = s.get(f"/api/v1/attempts/{paper['attempt_id']}/result").json()
    assert Decimal(result["score"]) == 5
    mcq = next(x for x in result["questions"] if x["type"] == "MCQ")
    assert mcq["solution"].startswith("B is right.")
    assert c.get(f"{URL}/{pid}").json()["checked_at"]
    # Students cannot use the admin tools.
    assert s.post(f"{URL}/{pid}/check", json={"checked": True}).status_code == 403
    assert s.post(f"{URL}/{pid}/fix", json={"solution": "x"}).status_code == 403


def test_admin_opens_paid_tests_students_do_not(bank, tick):
    c = bank["client"]
    tid = build_test(bank, is_free=False)
    publish(bank, tid)
    slug = c.get(f"/api/v1/admin/tests/{tid}").json()["slug"]
    s = student(bank, STUDENTS[0])
    assert s.post(f"/api/v1/tests/{slug}/start").status_code == 403
    assert c.get(f"/api/v1/tests/{slug}").json()["locked"] is False
    r = c.post(f"/api/v1/tests/{slug}/start")
    assert r.status_code == 200, r.text
