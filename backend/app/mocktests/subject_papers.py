"""Chapter tests for ICAR PG's other subjects (Horticulture, Agronomy, Dairy, ...), from their previous-year papers.

An exam that sets one paper per subject (`mock_tests.paper`) gets, for each subject except its main one, tests of 30
questions topic by topic. Each test carries its subject in `paper`, so the pages list it under that subject. Marks are
those of the papers. No question is used twice in a subject; dropped and bonus questions are left out.

    python -m app.mocktests.subject_papers            numbers only, changes nothing
    python -m app.mocktests.subject_papers --apply    build and open them (take a database backup first)
    python -m app.mocktests.subject_papers --undo     archive those nobody has opened
"""
import math
import sys
from collections import Counter, defaultdict

from sqlalchemy import func, insert, select, update
from sqlalchemy.orm import Session

from app.mocktests import builder, rechapter
from app.mocktests.rechapter import Item, arrange, contents, natural
from app.models import Attempt, Examination, MockTest, MockTestQuestion, MockTestSection, Question, Topic
from app.models.commerce import TestSeries, TestSeriesItem
from app.models.enums import MockTestKind, PublishStatus

EXAM, MAIN = "ICAR_PG", "Agricultural Engineering"


def ours(exam: Examination):
    return (MockTest.examination_id == exam.id, MockTest.kind == MockTestKind.TOPIC_WISE, MockTest.paper.is_not(None),
            MockTest.status == PublishStatus.PUBLISHED)


def plan(db: Session, exam: Examination) -> list[tuple[str, str, list[Item], int]]:
    """(subject, title, questions, marking scheme) of every test."""
    subjects: dict[str, dict[int, Item]] = defaultdict(dict)
    scheme: dict[str, int] = {}
    for r in db.execute(
            select(MockTest.paper, MockTest.duration_minutes, MockTest.pyq_year, MockTestQuestion.question_id,
                   MockTestQuestion.marks, MockTestQuestion.negative_marks_override, MockTestQuestion.position,
                   MockTestSection.marking_scheme_id, Topic.name, MockTest.id)
            .join(MockTestSection, MockTestSection.mock_test_id == MockTest.id)
            .join(MockTestQuestion, MockTestQuestion.section_id == MockTestSection.id)
            .join(Question, Question.id == MockTestQuestion.question_id).outerjoin(Topic, Topic.id == Question.topic_id)
            .where(MockTest.examination_id == exam.id, MockTest.kind == MockTestKind.PREVIOUS_YEAR,
                   MockTest.status == PublishStatus.PUBLISHED, MockTest.demo_of_id.is_(None),
                   MockTest.paper.is_not(None), MockTest.paper != MAIN, MockTestQuestion.removal.is_(None))
            .order_by(MockTest.pyq_year.desc(), MockTest.id, MockTestQuestion.position)):
        if scheme.setdefault(r.paper, r.marking_scheme_id) != r.marking_scheme_id:
            raise SystemExit(f"{r.paper}: the papers have different marking.")
        subjects[r.paper].setdefault(r.question_id, Item(
            r.question_id, r.name, r.marks, r.negative_marks_override, 1.0, r.id, (-r.pyq_year, r.id, r.position)))
    out = []
    for subject in sorted(subjects, key=natural):
        number: Counter = Counter()
        for name, items in arrange(subject, list(subjects[subject].values())):
            number[name] += 1
            out.append((subject, f"{name}: test {number[name]} ({exam.short_name} {subject})", items, scheme[subject]))
    return out


def summary(tests) -> str:
    n = Counter(t[0] for t in tests)
    sizes = Counter(len(t[2]) for t in tests)
    return "\n".join([f"{len(tests)} tests, {sum(len(t[2]) for t in tests)} questions; {sizes[rechapter.SIZE]} with "
                      f"{rechapter.SIZE}, shortest {min(sizes)}, longest {max(sizes)}", *(f"  {k}: {v}" for k, v in n.items())])


def apply(db: Session) -> str:
    exam = db.scalar(select(Examination).where(Examination.code == EXAM))
    if db.scalar(select(func.count(MockTest.id)).where(*ours(exam))):
        raise SystemExit("Already built.")
    tests = plan(db, exam)
    topic_of = {i: (t, s) for i, t, s in db.execute(select(Question.id, Question.topic_id, Question.subject_id))}
    packs = list(db.scalars(select(TestSeries.id).where(TestSeries.examination_id == exam.id, TestSeries.is_active)))
    place = {s: db.scalar(select(func.max(TestSeriesItem.position)).where(TestSeriesItem.series_id == s)) or 0 for s in packs}
    for subject, title, items, scheme_id in tests:
        topics = {topic_of[i.question_id] for i in items}
        topic_id, subject_id = topics.pop() if len(topics) == 1 else (None, None)
        t = MockTest(slug=builder._slug(title), title=title, examination_id=exam.id, kind=MockTestKind.TOPIC_WISE,
                     paper=subject, topic_id=topic_id, subject_id=subject_id, status=PublishStatus.DRAFT, is_free=False,
                     duration_minutes=5 * math.ceil(len(items) / 5), instructions=contents(subject, items))
        section = MockTestSection(position=0, name=subject, marking_scheme_id=scheme_id)
        t.sections.append(section)
        db.add(t)
        db.flush()
        db.execute(insert(MockTestQuestion), [
            dict(mock_test_id=t.id, section_id=section.id, question_id=i.question_id, position=p, marks=i.marks,
                 negative_marks_override=i.override) for p, i in enumerate(items)])
        builder.change_status(db, t, "publish")
        for s in packs:
            place[s] += 1
            db.add(TestSeriesItem(series_id=s, mock_test_id=t.id, position=place[s]))
    db.commit()
    return summary(tests)


def undo(db: Session) -> str:
    exam = db.scalar(select(Examination).where(Examination.code == EXAM))
    n = db.execute(update(MockTest).where(*ours(exam), MockTest.id.not_in(select(Attempt.mock_test_id)))
                   .values(status=PublishStatus.ARCHIVED), execution_options={"synchronize_session": False}).rowcount
    db.commit()
    return f"{n} tests archived."


def main(argv: list[str]) -> int:
    from app.core.db import SessionLocal
    db = SessionLocal()
    try:
        if "--apply" in argv:
            print(apply(db))
        elif "--undo" in argv:
            print(undo(db))
        else:
            print(summary(plan(db, db.scalar(select(Examination).where(Examination.code == EXAM)))))
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
