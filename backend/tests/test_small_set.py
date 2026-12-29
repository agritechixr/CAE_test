"""A first set of tests for a new exam, made from questions of other exams."""
import pytest
from sqlalchemy import func, select

from app.mocktests import small_set
from app.models import Examination, ExamPattern, MockTest, Question, QuestionExamination
from app.models.commerce import TestSeries, TestSeriesItem
from app.models.enums import MockTestKind, PublishStatus
from app.seed.data import EXAMINATIONS
from tests.test_mock_tests import publish_question
from tests.test_questions import admin  # noqa: F401  (fixture)

CODE = "UPSSSC_JE_AG"


def test_builds_the_exam_its_tests_and_its_pack(admin, db, monkeypatch):  # noqa: F811
    monkeypatch.setattr(small_set, "SIZE", 2)
    for n in range(8):
        publish_question(admin, stem=f"Which implement is number {n}?")
    ids = list(db.scalars(select(Question.id).order_by(Question.id)))
    subject = db.scalar(select(Question.subject_id))
    mock = lambda q: [{"name": "Engineering", "questions": [q]}]  # noqa: E731
    plan = {"exam": CODE, "about": "The Uttar Pradesh part is NOT in this test.", "mocks": [mock(ids[0]), mock(ids[1])],
            "chapters": [{"subject": "UPJE_AE", "topic": "Tractor", "questions": ids[2:5]},
                         {"subject": "UPJE_IT", "questions": ids[5:8]}]}
    twice = {**plan, "chapters": [{**plan["chapters"][0], "questions": ids[1:5]}]}
    assert small_set.wrong(db, twice) == [f"used twice: [{ids[1]}]"]
    with pytest.raises(SystemExit):
        small_set.apply(db, twice)

    small_set.apply(db, plan)
    exam = db.scalar(select(Examination).where(Examination.code == CODE))
    tests = list(db.scalars(select(MockTest).where(MockTest.examination_id == exam.id).order_by(MockTest.id)))
    assert [t.kind for t in tests] == [MockTestKind.FULL_LENGTH] * 2 + [MockTestKind.TOPIC_WISE] * 2 + [
        MockTestKind.SUBJECT_WISE] * 2
    assert [sum(len(s.questions) for s in t.sections) for t in tests] == [1, 1, 2, 1, 2, 1]
    assert all(t.status == PublishStatus.PUBLISHED for t in tests)
    assert [t.is_free for t in tests] == [True, False, True, False, False, False]
    assert tests[0].title.endswith("practice test 1: 1 of 100 questions") and "NOT in this test" in tests[0].instructions
    assert {s.marking_scheme.code for t in tests for s in t.sections} == {"QUARTER_NEGATIVE"}
    pack = db.scalar(select(TestSeries).where(TestSeries.examination_id == exam.id))
    assert db.scalar(select(func.count()).select_from(TestSeriesItem).where(TestSeriesItem.series_id == pack.id)) == 6
    assert db.scalar(select(func.count()).select_from(QuestionExamination).where(
        QuestionExamination.examination_id == exam.id)) == 8
    assert set(db.scalars(select(Question.subject_id))) == {subject}  # the questions stay in their own subject
    with pytest.raises(SystemExit):
        small_set.apply(db, plan)  # only once


@pytest.mark.parametrize("code", [CODE, "MPESB_G3_AE", "NSC_DT_AE", "OICL_AO_AG"])
def test_the_parts_of_the_paper_add_up(db, code):
    ex = next(e for e in EXAMINATIONS if e["code"] == code)
    for p in ex["patterns"]:
        assert sum(s["questions"] for s in p["blueprint"]["sections"]) == p["total_questions"]
    assert {c for p in ex["patterns"] for s in p["blueprint"]["sections"] for c in s["subject_codes"]} == {
        *ex["subjects"], *ex["general_subjects"]}
    assert not any(p.is_verified for p in db.scalars(select(ExamPattern).join(Examination).where(Examination.code == code)))


def test_an_exam_with_two_papers(admin, db):  # noqa: F811
    for n in range(4):
        publish_question(admin, stem=f"Which implement is number {n}?")
    ids = list(db.scalars(select(Question.id).order_by(Question.id)))
    mock = lambda paper, q: {"paper": paper, "parts": [{"name": "Part", "minutes": 1, "questions": [q]}]}  # noqa: E731
    small_set.apply(db, {"exam": "OICL_AO_AG", "about": {"Prelims": "first", "Mains": "second"},
                         "mocks": [mock("Prelims", ids[0]), mock("Prelims", ids[1]), mock("Mains", ids[2])],
                         "chapters": [{"subject": "OICL_AGRI", "topic": "Agronomy", "questions": ids[3:]}]})
    tests = list(db.scalars(select(MockTest).where(MockTest.kind == MockTestKind.FULL_LENGTH).order_by(MockTest.id)))
    names = {p.id: p.name for p in db.scalars(select(ExamPattern))}
    assert [(names[t.exam_pattern_id], t.instructions, t.is_free) for t in tests] == [
        ("Prelims", "first", True), ("Prelims", "first", False), ("Mains", "second", True)]
    assert [t.title.split(":")[0] for t in tests] == ["OICL AO Agriculture Prelims practice test 1",
                                                      "OICL AO Agriculture Prelims practice test 2",
                                                      "OICL AO Agriculture Mains practice test 1"]
