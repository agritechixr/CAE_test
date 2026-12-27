"""A release of new questions: drafts are published inside new chapter tests, and undo closes the tests."""
from sqlalchemy import select

from app.mocktests import chapter_release, rechapter
from app.models import Examination, MockTest, MockTestQuestion, Question
from app.models.enums import MockTestKind, PublishStatus, QuestionStatus
from tests.test_commerce import key, make_series  # noqa: F401
from tests.test_mock_tests import bank, build_test, publish, tick  # noqa: F401  (fixtures)
from tests.test_questions import admin  # noqa: F401  (fixture)


def test_release_and_undo(bank, db, tick, tmp_path):  # noqa: F811
    mock = build_test(bank, title="Full mock", is_free=False)
    publish(bank, mock)
    make_series(bank, [mock])
    codes = dict(db.execute(select(Question.code, Question.id)).all())
    for q in db.scalars(select(Question)):
        q.status, q.published_at = QuestionStatus.DRAFT, None
    db.commit()
    held = next(iter(codes))

    f = tmp_path / "m.json"
    tests, replaced, used = chapter_release.plan(db, {held})
    assert tests and not replaced and codes[held] not in used
    chapter_release.build(db, f, {held})
    assert chapter_release.check(db, f) == []
    drafts = list(db.scalars(select(MockTest).where(MockTest.status == PublishStatus.DRAFT)))
    assert drafts and all(q.status == QuestionStatus.DRAFT for q in db.scalars(select(Question)))  # nothing open yet

    chapter_release.open_(db, f)
    db.expire_all()
    for t in drafts:
        assert t.status == PublishStatus.PUBLISHED and t.kind == MockTestKind.TOPIC_WISE and not t.is_free
        qs = list(db.scalars(select(MockTestQuestion).where(MockTestQuestion.mock_test_id == t.id)))
        assert qs and len(qs) <= rechapter.SIZE and all(q.snapshot for q in qs)
    assert db.get(Question, codes[held]).status == QuestionStatus.DRAFT
    assert all(db.get(Question, i).status == QuestionStatus.PUBLISHED for i in used)

    chapter_release.undo(db, f)
    db.expire_all()
    assert all(t.status == PublishStatus.ARCHIVED for t in drafts)
    assert db.get(MockTest, mock).status == PublishStatus.PUBLISHED
    assert db.scalar(select(Examination.id)) is not None
