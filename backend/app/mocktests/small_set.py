"""A small first set of tests for a new exam, made from questions that are already published for other exams.

The plan is a JSON file (kept outside the repository): for each topic of the exam's subjects, the question ids of the
practice tests and of the chapter tests:

    {"exam": "UPSSSC_JE_AG",
     "topics": [{"subject": "UPJE_AE", "topic": "Tractor", "practice": [[1, 2], [3, 4]], "chapter": [5, 6, ...]}]}

Every topic gives the same place in every practice test. Chapter tests have 30 questions; only a topic's last one may
be shorter. No question is used twice, and the questions keep their own subject and topic.

    python -m app.mocktests.small_set PLAN.json           checks and numbers only, changes nothing
    python -m app.mocktests.small_set PLAN.json --apply   build and open them (take a database backup first)
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.mocktests import builder
from app.mocktests.rechapter import SIZE
from app.models import (
    Examination, ExamPattern, MarkingScheme, MockTest, MockTestQuestion, MockTestSection, Question, QuestionExamination,
    Subject, Topic,
)
from app.models.commerce import TestSeries, TestSeriesItem
from app.models.enums import MockTestKind, PublishStatus, QuestionStatus, QuestionType
from app.seed.data import EXAMINATIONS
from app.seed.run import add_exam

PRICE, DAYS = 199900, 365  # as every other exam pack


def wrong(db: Session, plan: dict) -> list[str]:
    """What is wrong with the plan (empty: nothing)."""
    out = []
    ids = [q for t in plan["topics"] for part in (*t["practice"], t["chapter"]) for q in part]
    if twice := [q for q, n in Counter(ids).items() if n > 1]:
        out.append(f"used twice: {twice[:10]}")
    good = set(db.scalars(select(Question.id).where(Question.id.in_(ids), Question.type == QuestionType.MCQ,
                                                    Question.status == QuestionStatus.PUBLISHED)))
    if missing := sorted(set(ids) - good):
        out.append(f"not a published single-answer question: {missing[:10]}")
    if len({len(t["practice"]) for t in plan["topics"]}) != 1:
        out.append("the topics do not have the same number of practice tests")
    return out


def _test(db: Session, exam: Examination, scheme: int, title: str, about: str | None, parts: list[tuple[str, list[int]]],
          minutes: int, **fields) -> MockTest:
    t = MockTest(slug=builder._slug(title), title=title, examination_id=exam.id, duration_minutes=minutes,
                 instructions=about, status=PublishStatus.DRAFT, **fields)
    t.sections = [MockTestSection(position=n, name=name, marking_scheme_id=scheme) for n, (name, _) in enumerate(parts)]
    db.add(t)
    db.flush()
    for section, (_, ids) in zip(t.sections, parts):
        section.questions = [MockTestQuestion(mock_test_id=t.id, question_id=q, position=p, marks=1)
                             for p, q in enumerate(ids)]
    db.flush()
    builder.change_status(db, t, "publish")
    return t


def apply(db: Session, plan: dict) -> str:
    code = plan["exam"]
    if errors := wrong(db, plan):
        raise SystemExit("; ".join(errors))
    if db.scalar(select(func.count(MockTest.id)).join(Examination, Examination.id == MockTest.examination_id)
                 .where(Examination.code == code)):
        raise SystemExit("This exam has tests already.")
    exam = add_exam(db, code)
    short, seed = exam.short_name, next(e for e in EXAMINATIONS if e["code"] == code)
    pattern = db.scalar(select(ExamPattern).where(ExamPattern.examination_id == exam.id, ExamPattern.is_active))
    scheme = db.scalar(select(MarkingScheme.id).where(MarkingScheme.id == pattern.marking_scheme_id))
    pace = pattern.duration_minutes / pattern.total_questions  # minutes for one question, as in the paper
    subjects = {s.code: s for s in db.scalars(select(Subject).where(Subject.code.in_(seed["subjects"])))}

    tests: list[MockTest] = []
    left_out = [s for s in pattern.blueprint["sections"] if s["subject_codes"][0] not in subjects]
    missing, names = sum(s["questions"] for s in left_out), " and ".join(s["name"] for s in left_out)
    for n in range(len(plan["topics"][0]["practice"])):
        parts = [(subjects[c].name, [q for t in plan["topics"] if t["subject"] == c for q in t["practice"][n]])
                 for c in seed["subjects"]]
        size = sum(len(ids) for _, ids in parts)
        about = (f"{size} questions, 1 mark each: " + " and ".join(f"{name} {len(ids)}" for name, ids in parts)
                 + ". One-fourth of a mark is cut for a wrong answer.\n\n"
                 + f"The real paper has {pattern.total_questions} questions. The {missing} questions of "
                   f"\"{names}\" are NOT in this test: prepare that part separately.")
        tests.append(_test(db, exam, scheme, f"{short} practice test {n + 1}: {size} of {pattern.total_questions} questions",
                           about, parts, math.ceil(size * pace), kind=MockTestKind.FULL_LENGTH, is_free=n == 0))
    for i, t in enumerate(plan["topics"]):
        subject = subjects[t["subject"]]
        topic = db.scalar(select(Topic).where(Topic.subject_id == subject.id, Topic.name == t["topic"],
                                              Topic.parent_id.is_(None)))
        if topic is None:
            raise SystemExit(f"No topic {t['topic']} in {subject.code}.")
        for n, start in enumerate(range(0, len(t["chapter"]), SIZE), 1):
            ids = t["chapter"][start:start + SIZE]
            tests.append(_test(db, exam, scheme, f"{topic.name}: test {n} ({short})", None, [(subject.name, ids)],
                               5 * math.ceil(len(ids) * pace / 5), kind=MockTestKind.TOPIC_WISE, subject_id=subject.id,
                               topic_id=topic.id, is_free=i == 0 and n == 1))

    title = f"{short} complete pack"
    pack = TestSeries(slug=f"{code.lower().replace('_', '-')}-complete-pack", title=title, examination_id=exam.id, price_paise=PRICE,
                      validity_days=DAYS, is_free=False, is_active=True,
                      description=f"Every {short} test on the site for 1 year: practice tests and chapter-wise tests, with "
                                  f"solutions, result analysis and ranks. Questions of \"{names}\" are not included yet. "
                                  "New tests published during the year are added to the pack at no extra cost.")
    db.add(pack)
    db.flush()
    db.add_all(TestSeriesItem(series_id=pack.id, mock_test_id=t.id, position=p) for p, t in enumerate(tests, 1))
    used = {mq.question_id for t in tests for s in t.sections for mq in s.questions}
    db.add_all(QuestionExamination(question_id=q, examination_id=exam.id) for q in sorted(used))
    db.commit()
    return f"{len(tests)} tests open with {len(used)} questions; pack {pack.slug}."


def main(argv: list[str]) -> int:
    from app.core.db import SessionLocal
    plan = json.loads(Path(argv[1]).read_text())
    db = SessionLocal()
    try:
        if "--apply" in argv:
            print(apply(db, plan))
        else:
            for t in plan["topics"]:
                print(f"{t['topic']}: practice {[len(p) for p in t['practice']]}, chapter {len(t['chapter'])}")
            print("; ".join(wrong(db, plan)) or "Nothing wrong found.")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
