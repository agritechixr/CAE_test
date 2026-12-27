"""Option explanations: shown on the result page only, and never on a question whose options or answer changed."""
from sqlalchemy import select

from app.models import Question
from app.questions import option_notes
from tests.test_mock_tests import STUDENTS, answers, bank, build_test, publish, student, tick  # noqa: F401  (fixtures)
from tests.test_questions import admin  # noqa: F401  (fixture)


def _item(db, code, **changes):
    q = db.scalar(select(Question).where(Question.code == code))
    return {"options": [o.content for o in q.options], "correct": [o.position for o in q.options if o.is_correct],
            "notes": [f"Note {i}" for i in range(len(q.options) - 1)] + [None]} | changes


def _mcq(paper):
    return next(q for q in paper["questions"] if q["type"] == "MCQ")


def test_notes_are_shown_after_the_test_only(bank, db, tick):
    full = publish(bank, build_test(bank))  # published before the notes were written
    code = bank["mcq"]["code"]
    db.scalar(select(Question).where(Question.code == code)).is_numerical = False
    s = student(bank, STUDENTS[0])
    item = _item(db, code)
    assert option_notes.load(db, {code: item, "NO-SUCH-Q": item}) == {"saved": 1, "unknown": ["NO-SUCH-Q"], "rejected": {}}
    db.commit()
    started = s.post(f"/api/v1/tests/{full['slug']}/start")
    assert "Note 0" not in started.text and "option_notes" not in started.text
    paper = started.json()
    s.post(f"/api/v1/attempts/{paper['attempt_id']}/submit", json=answers(paper, mcq=[0]))
    url = f"/api/v1/attempts/{paper['attempt_id']}/result"
    result = s.get(url).json()
    assert _mcq(result)["option_notes"] == item["notes"]
    assert all(q["option_notes"] is None for q in result["questions"] if q["type"] != "MCQ")

    # The bank's question gets another option text: the test's frozen copy no longer matches, so no notes.
    q = db.scalar(select(Question).where(Question.code == code))
    q.options[-1].content = "Something else"
    db.commit()
    assert _mcq(s.get(url).json())["option_notes"] is None


def test_notes_that_do_not_fit_are_rejected(bank, db):
    code = bank["mcq"]["code"]
    q = db.scalar(select(Question).where(Question.code == code))
    q.is_numerical = False
    good = _item(db, code)
    for bad in ({"correct": [3]}, {"notes": ["one"]}, {"notes": [None] * 4}, {"notes": ["x" * 401, None, None, None]},
                {"options": ["a", "b", "c", "d"]}):
        assert code in option_notes.load(db, {code: good | bad})["rejected"]
    q.is_numerical = True
    assert option_notes.load(db, {code: good})["rejected"] == {code: "not a theory question"}
    assert q.option_notes is None


def test_editing_the_options_removes_the_notes(bank, db):
    code = bank["mcq"]["code"]
    q = db.scalar(select(Question).where(Question.code == code))
    q.is_numerical = False
    assert option_notes.load(db, {code: _item(db, code)})["saved"] == 1
    db.commit()
    url = f"/api/v1/admin/questions/{q.public_id}"
    body = {k: v for k, v in bank["client"].get(url).json().items()
            if k in ("type", "stem", "options", "solution", "difficulty", "default_marks", "exam_codes", "source")}
    body["subject_id"], body["is_numerical"] = q.subject_id, False
    same = bank["client"].put(url, json=body | {"solution": "A clearer solution."})
    assert same.status_code == 200, same.text
    db.expire_all()
    assert q.option_notes  # only the solution changed
    body["options"][-1]["content"] = "Another option"
    assert bank["client"].put(url, json=body).status_code == 200
    db.expire_all()
    assert q.option_notes is None
