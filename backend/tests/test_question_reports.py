"""Students report questions; admins reply, close, and push a corrected question into tests."""
from decimal import Decimal

from tests.test_mock_tests import STUDENTS, answers, bank, build_test, publish, student, tick  # noqa: F401  (fixtures)
from tests.test_questions import act, admin, mcq  # noqa: F401  (fixture)


def _paper(bank, who=0):
    full = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[who])
    paper = s.post(f"/api/v1/tests/{full['slug']}/start").json()
    return s, paper, {q["type"]: q["id"] for q in paper["questions"]}


def test_student_reports_during_the_test_and_sees_it(bank, tick):
    s, paper, ids = _paper(bank)
    url = f"/api/v1/attempts/{paper['attempt_id']}/questions/{ids['MCQ']}/report"
    assert s.post(url, json={"reason": "other"}).status_code == 422  # "other" needs a comment
    r = s.post(url, json={"reason": "wrong_answer", "comment": "Disc plough is also primary tillage."})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "open"
    # Reporting again updates the same report.
    s.post(url, json={"reason": "unclear", "comment": "Which crop?"})
    mine = s.get(f"/api/v1/attempts/{paper['attempt_id']}/reports").json()
    assert len(mine) == 1 and mine[0]["question_id"] == ids["MCQ"] and mine[0]["reason"] == "unclear"

    # Admin sees it, with the test and the question number.
    c = bank["client"]
    page = c.get("/api/v1/admin/reports").json()
    assert page["total"] == 1 and page["counts"]["open"] == 1
    item = page["items"][0]
    assert item["question_code"] == bank["mcq"]["code"] and item["question_number"] == 1
    assert item["comment"] == "Which crop?" and item["reporter_name"] == STUDENTS[0]["name"]
    assert c.get(f"/api/v1/admin/questions/{bank['mcq']['public_id']}/reports").json()[0]["id"] == item["id"]

    r = c.patch(f"/api/v1/admin/reports/{item['id']}", json={"status": "rejected", "admin_reply": "The crop is wheat."})
    assert r.status_code == 200 and r.json()["status"] == "rejected"
    mine = s.get(f"/api/v1/attempts/{paper['attempt_id']}/reports").json()
    assert mine[0]["status"] == "rejected" and mine[0]["admin_reply"] == "The crop is wheat."
    assert c.get("/api/v1/admin/reports").json()["total"] == 0  # open ones by default
    reviewed = c.get("/api/v1/admin/reports?status=reviewed").json()
    assert [r["id"] for r in reviewed["items"]] == [item["id"]] and reviewed["items"][0]["resolved_at"]

    # Fixed ones are kept there too; opening one again takes it back to the reported list.
    c.patch(f"/api/v1/admin/reports/{item['id']}", json={"status": "fixed"})
    assert c.get("/api/v1/admin/reports?status=reviewed").json()["total"] == 1
    c.patch(f"/api/v1/admin/reports/{item['id']}", json={"status": "open"})
    assert c.get("/api/v1/admin/reports?status=reviewed").json()["total"] == 0
    assert c.get("/api/v1/admin/reports").json()["total"] == 1


def test_students_cannot_report_others_attempts_or_see_admin_reports(bank, tick):
    s, paper, ids = _paper(bank)
    other = student(bank, STUDENTS[1])
    url = f"/api/v1/attempts/{paper['attempt_id']}/questions/{ids['MCQ']}/report"
    assert other.post(url, json={"reason": "unclear"}).status_code == 404
    assert s.post(f"/api/v1/attempts/{paper['attempt_id']}/questions/999999/report",
                  json={"reason": "unclear"}).status_code == 404
    assert s.get("/api/v1/admin/reports").status_code == 403
    assert s.post(url, json={"reason": "unclear", "comment": "x" * 1001}).status_code == 422


def test_fixing_the_answer_remarks_attempts(bank, tick):
    c = bank["client"]
    s, paper, ids = _paper(bank)
    # The student picks option B (position 1); the key says A.
    r = s.post(f"/api/v1/attempts/{paper['attempt_id']}/submit", json=answers(paper, mcq=[1]))
    before = Decimal(r.json()["score"])
    s.post(f"/api/v1/attempts/{paper['attempt_id']}/questions/{ids['MCQ']}/report",
           json={"reason": "wrong_answer", "comment": "B is right."})

    pid = bank["mcq"]["public_id"]
    body = mcq(bank, options=[{"content": "Mould board plough"}, {"content": "Seed drill", "is_correct": True},
                              {"content": "Sprayer"}, {"content": "Thresher"}])
    assert c.put(f"/api/v1/admin/questions/{pid}", json=body).status_code == 200
    # Still in review: not pushed to tests yet.
    assert c.post(f"/api/v1/admin/questions/{pid}/apply-to-tests").status_code == 409
    assert act(bank, pid, "publish").status_code == 200
    r = c.post(f"/api/v1/admin/questions/{pid}/apply-to-tests", json={"admin_reply": "Thanks, corrected."})
    assert r.status_code == 200, r.text
    out = r.json()
    assert len(out["tests_updated"]) == 1 and out["attempts_remarked"] == 1 and out["reports_closed"] == 1
    after = Decimal(s.get(f"/api/v1/attempts/{paper['attempt_id']}/result").json()["score"])
    assert after > before
    mine = s.get(f"/api/v1/attempts/{paper['attempt_id']}/reports").json()
    assert mine[0]["status"] == "fixed" and mine[0]["admin_reply"] == "Thanks, corrected."
    # Nothing left to change: applying again updates nothing.
    assert c.post(f"/api/v1/admin/questions/{pid}/apply-to-tests").json()["tests_updated"] == []


def test_fix_is_not_pushed_when_the_options_change_shape(bank, tick):
    c = bank["client"]
    _paper(bank)
    pid = bank["mcq"]["public_id"]
    body = mcq(bank, options=[{"content": "Mould board plough", "is_correct": True}, {"content": "Seed drill"},
                              {"content": "Sprayer"}])
    assert c.put(f"/api/v1/admin/questions/{pid}", json=body).status_code == 200
    act(bank, pid, "publish")
    out = c.post(f"/api/v1/admin/questions/{pid}/apply-to-tests").json()
    assert out["tests_updated"] == [] and len(out["tests_skipped"]) == 1
