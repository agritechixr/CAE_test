"""A first set of tests for a new exam, made from questions of other exams."""
import pytest
from sqlalchemy import func, select

from app.mocktests import small_set
from app.models import Examination, ExamPattern, MockTest, Question, QuestionExamination, Subject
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
    plan = {"exam": CODE, "topics": [
        {"subject": "UPJE_AE", "topic": "Tractor", "practice": [[ids[0]], [ids[1]]], "chapter": ids[2:5]},
        {"subject": "UPJE_IT", "topic": "Computer Basics and Office Software", "practice": [[ids[5]], [ids[6]]],
         "chapter": [ids[7]]}]}
    twice = {**plan, "topics": [{**plan["topics"][0], "chapter": ids[1:5]}]}
    assert small_set.wrong(db, twice) == [f"used twice: [{ids[1]}]"]
    with pytest.raises(SystemExit):
        small_set.apply(db, twice)

    small_set.apply(db, plan)
    exam = db.scalar(select(Examination).where(Examination.code == CODE))
    tests = list(db.scalars(select(MockTest).where(MockTest.examination_id == exam.id).order_by(MockTest.id)))
    assert [t.kind for t in tests] == [MockTestKind.FULL_LENGTH] * 2 + [MockTestKind.TOPIC_WISE] * 3
    assert [sum(len(s.questions) for s in t.sections) for t in tests] == [2, 2, 2, 1, 1]
    assert all(t.status == PublishStatus.PUBLISHED for t in tests)
    assert [t.is_free for t in tests] == [True, False, True, False, False]
    assert "20 questions" in tests[0].instructions and "NOT in this test" in tests[0].instructions
    assert {s.marking_scheme.code for t in tests for s in t.sections} == {"QUARTER_NEGATIVE"}
    pack = db.scalar(select(TestSeries).where(TestSeries.examination_id == exam.id))
    assert db.scalar(select(func.count()).select_from(TestSeriesItem).where(TestSeriesItem.series_id == pack.id)) == 5
    assert db.scalar(select(func.count()).select_from(QuestionExamination).where(
        QuestionExamination.examination_id == exam.id)) == 8
    assert set(db.scalars(select(Question.subject_id))) == {subject}  # the questions stay in their own subject
    with pytest.raises(SystemExit):
        small_set.apply(db, plan)  # only once


def test_the_parts_of_the_paper_add_up(db):
    ex = next(e for e in EXAMINATIONS if e["code"] == CODE)
    for p in ex["patterns"]:
        assert sum(s["questions"] for s in p["blueprint"]["sections"]) == p["total_questions"]
        assert {c for s in p["blueprint"]["sections"] for c in s["subject_codes"]} == {*ex["subjects"], *ex["general_subjects"]}
    assert db.scalar(select(func.count(Subject.id)).where(Subject.code.like("UPJE_%"))) == 3
    assert db.scalar(select(ExamPattern).join(Examination).where(Examination.code == CODE)).is_verified is False
