"""Full mocks of BPSC's two general papers, listed with the engineering papers under "Full mock tests".

General Knowledge: new full mocks from the published question bank, the same share of every subject in each, Bihar's
own questions included, and no question twice. General Hindi: its full tests exist already and only move from the
chapter tests to the full mocks.

    python -m app.mocktests.general_mocks           numbers only, changes nothing
    python -m app.mocktests.general_mocks --apply   build and open them (take a database backup first)
"""
import random
import sys
from collections import defaultdict

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.mocktests import builder
from app.models import (
    Examination, MarkingScheme, MockTest, MockTestQuestion, MockTestSection, Question, QuestionExamination, Subject, Topic,
)
from app.models.commerce import TestSeries, TestSeriesItem
from app.models.enums import MockTestKind, PublishStatus, QuestionStatus, QuestionType

EXAM, SUBJECT, TESTS, MINUTES = "BPSC_AE", "BR_GK", 5, 120
TITLE = "BPSC General Knowledge full-length mock test {}"
HINDI = "BPSC General Hindi % full test %"
# questions of each topic in one test: 100 in all
SHARE = {"Bihar General Knowledge": 15, "History": 17, "Art, Culture and Festivals": 5, "Geography": 13,
         "Indian Polity": 13, "Economy and Government Schemes": 10, "General Science": 20,
         "Awards, Books and Personalities": 4, "Sports": 3}
ABOUT = ("Practice for the BPSC General Knowledge paper: {n} questions, 1 mark each, 2 hours. No marks are cut for a "
         "wrong answer in this practice test; check the marking rule in the official notice of your exam.")


def pick(db: Session, exam: Examination) -> list[list[tuple[str, int]]]:
    """The (topic, question id) lists of the tests."""
    pool = defaultdict(list)
    for topic, q in db.execute(
            select(Topic.name, Question.id).join(Question, Question.topic_id == Topic.id)
            .join(Subject, Subject.id == Question.subject_id)
            .join(QuestionExamination, QuestionExamination.question_id == Question.id)
            .where(QuestionExamination.examination_id == exam.id, Subject.code.in_((SUBJECT, "GEN_AWARENESS")),
                   Question.status == QuestionStatus.PUBLISHED, Question.type == QuestionType.MCQ, Topic.name.in_(SHARE))
            .order_by(Question.id)):
        pool[topic].append(q)
    tests: list[list[tuple[str, int]]] = [[] for _ in range(TESTS)]
    for topic, n in SHARE.items():
        if len(pool[topic]) < n * TESTS:
            raise SystemExit(f"Only {len(pool[topic])} questions on {topic}; {n * TESTS} are needed.")
        random.Random(topic).shuffle(pool[topic])
        for i, t in enumerate(tests):
            t += [(topic, q) for q in pool[topic][i * n:(i + 1) * n]]
    return tests


def apply(db: Session) -> str:
    exam = db.scalar(select(Examination).where(Examination.code == EXAM))
    if db.scalar(select(MockTest.id).where(MockTest.title == TITLE.format(1))):
        raise SystemExit("Already built.")
    subject = db.scalar(select(Subject.id).where(Subject.code == SUBJECT))
    scheme = db.scalar(select(MarkingScheme.id).where(MarkingScheme.code == "NO_NEGATIVE"))
    packs = list(db.scalars(select(TestSeries.id).where(TestSeries.examination_id == exam.id, TestSeries.is_active)))
    place = {s: db.scalar(select(func.max(TestSeriesItem.position)).where(TestSeriesItem.series_id == s)) or 0 for s in packs}
    for n, chosen in enumerate(pick(db, exam), 1):
        title = TITLE.format(n)
        t = MockTest(slug=builder._slug(title), title=title, examination_id=exam.id, subject_id=subject,
                     kind=MockTestKind.FULL_LENGTH, duration_minutes=MINUTES, instructions=ABOUT.format(n=len(chosen)),
                     status=PublishStatus.DRAFT, is_free=False)
        section = MockTestSection(position=0, name="General Knowledge", marking_scheme_id=scheme)
        t.sections.append(section)
        db.add(t)
        db.flush()
        section.questions = [MockTestQuestion(mock_test_id=t.id, question_id=q, position=p, marks=1)
                             for p, (_, q) in enumerate(chosen)]
        db.flush()
        builder.change_status(db, t, "publish")
        for s in packs:
            place[s] += 1
            db.add(TestSeriesItem(series_id=s, mock_test_id=t.id, position=place[s]))
    moved = db.execute(update(MockTest).where(MockTest.title.like(HINDI), MockTest.examination_id == exam.id)
                       .values(kind=MockTestKind.FULL_LENGTH)).rowcount
    db.commit()
    return f"{TESTS} General Knowledge full mocks open; {moved} General Hindi full tests moved to the full mocks."


def main(argv: list[str]) -> int:
    from app.core.db import SessionLocal
    db = SessionLocal()
    try:
        if "--apply" in argv:
            print(apply(db))
        else:
            tests = pick(db, db.scalar(select(Examination).where(Examination.code == EXAM)))
            print(f"{len(tests)} tests of {[len(t) for t in tests]} questions, "
                  f"{len({q for t in tests for _, q in t})} different questions")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
