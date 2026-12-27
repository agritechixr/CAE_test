"""Chapter tests of an exam's other subjects, made from their previous-year papers."""
from sqlalchemy import select

from app.mocktests import subject_papers
from app.models import MockTest, MockTestQuestion
from app.models.enums import MockTestKind, PublishStatus
from tests.test_commerce import key, make_series  # noqa: F401
from tests.test_mock_tests import bank, build_test, publish, tick  # noqa: F401  (fixtures)
from tests.test_questions import admin  # noqa: F401  (fixture)


def test_build_once_and_undo(bank, db, tick):  # noqa: F811
    ids = [build_test(bank, title=f"{paper} 2024 paper", exam_code="ICAR_PG", kind="previous_year", pyq_year=2024,
                      paper=paper, is_free=False) for paper in ("Horticulture", "Agricultural Engineering")]
    for i in ids:
        publish(bank, i)
    make_series(bank, ids, exam_code="ICAR_PG")
    subject_papers.apply(db)
    made = list(db.scalars(select(MockTest).where(MockTest.kind == MockTestKind.TOPIC_WISE)))
    assert made and all(t.paper == "Horticulture" and t.status == PublishStatus.PUBLISHED and not t.is_free for t in made)
    questions = list(db.scalars(select(MockTestQuestion).where(MockTestQuestion.mock_test_id.in_([t.id for t in made]))))
    assert len(questions) == len({q.question_id for q in questions}) == 3 and all(q.snapshot for q in questions)
    subject_papers.undo(db)
    db.expire_all()
    assert all(t.status == PublishStatus.ARCHIVED for t in made)
    assert db.get(MockTest, ids[0]).status == PublishStatus.PUBLISHED
