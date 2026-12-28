"""BPSC paper rule: choice E ("not attempted") costs nothing, a blank question loses 1/3 mark, a wrong answer loses nothing."""
from decimal import Decimal

from sqlalchemy import select

from app.models import MarkingScheme, MockTest
from app.mocktests import paper_rules
from tests.test_mock_tests import STUDENTS, publish, publish_question, student, tick  # noqa: F401  (fixtures)
from tests.test_questions import admin  # noqa: F401  (fixture)


def paper(admin, kind, scheme, exam="BPSC_AE", n=4):
    c = admin["client"]
    qs = [publish_question(admin, stem=f"Which plough is number {i}?", exam_codes=[exam]) for i in range(n)]
    topic = {"topic_id": admin["topic"].id} if kind == "topic_wise" else {}
    r = c.post("/api/v1/admin/tests", json={**topic, "title": f"{exam} {kind}", "exam_code": exam, "kind": kind, "duration_minutes": 30,
                                              "is_free": True, "instructions": "MCQs carry 1 mark with ⅓ mark deducted for a wrong answer."})
    assert r.status_code == 201, r.text
    tid = r.json()["id"]
    r = c.put(f"/api/v1/admin/tests/{tid}/sections", json={"sections": [{"name": "Paper", "marking_scheme_code": scheme,
              "questions": [{"question_id": q["public_id"], "marks": "2"} for q in qs]}]})
    assert r.status_code == 200, r.text
    return publish(admin, tid)


def take(admin, test, choices):
    """Start, mark the choices (None: never touched) and submit. Returns (paper, result)."""
    s = student(admin, STUDENTS[0])
    p = s.post(f"/api/v1/tests/{test['slug']}/start").json()
    answers = [{"question_id": q["id"], "selected": sel, "seq": i + 1}
               for i, (q, sel) in enumerate(zip(p["questions"], choices)) if sel is not None]
    r = s.post(f"/api/v1/attempts/{p['attempt_id']}/submit", json={"answers": answers})
    assert r.status_code == 200, r.text
    return s, p, s.get(f"/api/v1/attempts/{p['attempt_id']}/result").json()


def test_full_mock_has_choice_e_and_cuts_blank_questions(admin, db, tick):
    before = {m.code: dict(m.rules) for m in db.scalars(select(MarkingScheme))}
    t = paper(admin, "full_length", "NO_NEGATIVE", n=5)
    # correct, wrong, E, opened but cleared, never touched
    s, p, r = take(admin, t, [[0], [1], [4], [], None])
    q = p["questions"][0]
    assert q["skip_position"] == 4 and Decimal(q["blank_marks"]) == Decimal("0.33") and Decimal(q["negative_marks"]) == 0
    assert Decimal(r["score"]) == Decimal("1.3333")  # 2 - 2 x 1/3
    assert (r["correct"], r["incorrect"], r["unanswered"]) == (1, 1, 3)
    assert [Decimal(x["marks_awarded"]) for x in r["questions"]] == [2, 0, 0, Decimal("-0.3333"), Decimal("-0.3333")]
    assert r["questions"][2]["selected"] == [4] and r["questions"][2]["outcome"] == "unanswered"
    assert abs(Decimal(r["sections"][0]["score"]) - Decimal("1.3333")) < Decimal("0.001")
    info = s.get(f"/api/v1/tests/{t['slug']}").json()
    assert "left blank" in info["marking"][0]["text"] and "Not attempted" in info["marking"][0]["text"]
    review = admin["client"].get(f"/api/v1/admin/tests/{t['id']}/review").json()
    assert [x["answered"] for x in review["questions"]] == [1, 1, 0, 0, 0]
    db.expire_all()
    assert {m.code: dict(m.rules) for m in db.scalars(select(MarkingScheme))} == before  # nothing stored


def test_unknown_option_is_still_refused(admin, tick):
    t = paper(admin, "full_length", "NO_NEGATIVE", n=1)
    s = student(admin, STUDENTS[0])
    p = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    body = {"answers": [{"question_id": p["questions"][0]["id"], "selected": [5], "seq": 1}]}
    assert s.put(f"/api/v1/attempts/{p['attempt_id']}/answers", json=body).status_code == 422


def test_chapter_test_cuts_nothing(admin, tick):
    t = paper(admin, "topic_wise", "GATE")
    s, p, r = take(admin, t, [[0], [1], [], None])
    assert p["questions"][0]["skip_position"] is None and Decimal(r["score"]) == 2
    info = s.get(f"/api/v1/tests/{t['slug']}").json()
    assert "no negative marking" in info["marking"][0]["text"]
    assert info["instructions"] == "MCQs carry 1 mark with no mark cut for a wrong answer."


def test_other_exams_and_old_papers_are_not_changed(admin, db, tick):
    gate = paper(admin, "full_length", "GATE", exam="GATE_AG")
    _, p, r = take(admin, gate, [[0], [1], [], None])
    assert p["questions"][0]["skip_position"] is None
    assert Decimal(r["score"]) == Decimal("1.3333")  # 2 - 2/3 for the wrong answer
    test = db.scalar(select(MockTest).where(MockTest.id == gate["id"]))
    assert not paper_rules.applies(test, "GATE_AG") and paper_rules.applies(test, "BPSC_AE")
    db.expunge(test)
    test.slug = next(iter(paper_rules.OPENED_BEFORE))
    assert not paper_rules.applies(test, "BPSC_AE")  # students had opened it before the rule
