"""Chapter tests of one size: how a chapter's questions are shared out, and the switch and undo on a database."""
from sqlalchemy import select

from app.mocktests import rechapter
from app.mocktests.rechapter import Item, arrange
from app.models import MockTest, MockTestQuestion, Question, Subject
from app.models.enums import PublishStatus
from tests.test_commerce import key, make_series  # noqa: F401
from tests.test_mock_tests import STUDENTS, bank, build_test, publish, student, tick  # noqa: F401  (fixtures)
from tests.test_questions import admin  # noqa: F401  (fixture)


def items(topic, n, start=0):
    return [Item(start + i, topic, 1, None, 1.0, 1, (i,)) for i in range(n)]


def sizes(tests):
    return [(name, len(qs)) for name, qs in tests]


def test_a_topic_with_enough_questions_gets_its_own_tests_and_the_rest_is_mixed():
    got = arrange("Soil", items("Bunds", 70) + items("Gullies", 45, 100) + items("Dams", 12, 200))
    # 10 + 15 + 12 = 37 questions are left over: 30 and 7, shared as 19 and 18
    assert sizes(got) == [("Bunds", 30), ("Bunds", 30), ("Gullies", 30), ("Soil, mixed topics", 19),
                          ("Soil, mixed topics", 18)]
    ids = [i.question_id for _, qs in got for i in qs]
    assert len(ids) == len(set(ids)) == 127


def test_only_the_last_test_is_shorter_and_never_tiny():
    assert sizes(arrange("Soil", items("Soil", 60))) == [("Soil", 30), ("Soil", 30)]
    assert [n for _, n in sizes(arrange("Soil", items("Soil", 50)))] == [30, 20]
    assert [n for _, n in sizes(arrange("Soil", items("Soil", 62)))] == [30, 16, 16]  # not 30, 30, 2
    assert [n for _, n in sizes(arrange("Soil", items("Soil", 33)))] == [17, 16]
    assert sizes(arrange("Soil", items("Soil", 6))) == [("Soil", 6)]  # a very small chapter


def test_switch_and_undo(bank, db, tick, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(rechapter, "SIZE", 2)
    code = db.scalar(select(Subject.code).join(Question, Question.subject_id == Subject.id))
    a = build_test(bank, title="Chapter practice A", kind="subject_wise", subject_code=code, is_free=False)
    b = build_test(bank, title="Chapter practice B", exam_code="ICAR_PG", kind="subject_wise", subject_code=code, is_free=False)
    publish(bank, a)
    kept = publish(bank, b)
    make_series(bank, [a])
    db.get(MockTest, b).is_free = True
    db.commit()
    r = student(bank, STUDENTS[0]).post(f"/api/v1/tests/{kept['slug']}/start")
    assert r.status_code == 200, r.text  # opened by a student: stays as it is

    f = tmp_path / "m.json"
    new, old, stay = rechapter.plan(db)
    assert [t.id for t in stay] == [b] and [t.id for t in old] == [a]
    rechapter.build(db, f)
    assert db.get(MockTest, a).status == PublishStatus.PUBLISHED
    drafts = list(db.scalars(select(MockTest).where(MockTest.status == PublishStatus.DRAFT)))
    assert len(drafts) == len(new)
    assert rechapter.check(db, f) == []

    rechapter.switch(db, f)
    db.expire_all()
    assert db.get(MockTest, a).status == PublishStatus.ARCHIVED
    assert db.get(MockTest, b).status == PublishStatus.PUBLISHED
    for t in drafts:
        assert t.status == PublishStatus.PUBLISHED
        assert all(q.snapshot for q in db.scalars(select(MockTestQuestion).where(MockTestQuestion.mock_test_id == t.id)))
    rechapter.undo(db, f)
    db.expire_all()
    assert db.get(MockTest, a).status == PublishStatus.PUBLISHED
    assert all(t.status == PublishStatus.ARCHIVED for t in drafts)
