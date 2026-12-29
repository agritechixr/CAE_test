"""A first set of tests for a new exam, made from questions that are already published for other exams.

The exam, its subjects and its pattern come from app/seed/data.py. The tests come from a plan, a JSON file kept
outside the repository:

    {"exam": "NSC_DT_AE", "about": "shown before every full mock",
     "mocks": [[{"name": "Professional Knowledge", "minutes": 60, "questions": [1, 2, ...]}, ...], ...],
     "chapters": [{"subject": "FARM_POWER", "topic": "Tractors and Power Tillers", "questions": [5, 6, ...]}, ...]}

An exam with two papers (Prelims, Mains) gives each mock its paper, and "about" for each paper:

    "about": {"Prelims": "...", "Mains": "..."}, "mocks": [{"paper": "Prelims", "parts": [{"name": ...}, ...]}, ...]

"minutes" is given for every part of a mock or for none. A chapter without "topic" covers the whole subject. Chapter
tests have 30 questions; only a chapter's last one may be shorter. No question is used twice, and the questions keep
their own subject and topic.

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
    Examination, ExamPattern, MockTest, MockTestQuestion, MockTestSection, Question, QuestionExamination, Subject, Topic,
)
from app.models.commerce import TestSeries, TestSeriesItem
from app.models.enums import MockTestKind, PublishStatus, QuestionStatus, QuestionType
from app.seed.run import add_exam

PRICE, DAYS = 199900, 365  # as every other exam pack


def _mocks(plan: dict) -> list[tuple[str | None, list[dict]]]:
    """Each mock's paper (None: the exam has one paper) and parts."""
    return [(m["paper"], m["parts"]) if isinstance(m, dict) else (None, m) for m in plan["mocks"]]


def wrong(db: Session, plan: dict) -> list[str]:
    """What is wrong with the plan (empty: nothing)."""
    out = []
    ids = [q for part in (*(p for _, m in _mocks(plan) for p in m), *plan["chapters"]) for q in part["questions"]]
    if twice := [q for q, n in Counter(ids).items() if n > 1]:
        out.append(f"used twice: {twice[:10]}")
    good = set(db.scalars(select(Question.id).where(Question.id.in_(ids), Question.type == QuestionType.MCQ,
                                                    Question.status == QuestionStatus.PUBLISHED)))
    if missing := sorted(set(ids) - good):
        out.append(f"not a published single-answer question: {missing[:10]}")
    shapes = {(paper, tuple((p["name"], len(p["questions"])) for p in m)) for paper, m in _mocks(plan)}
    if len(shapes) > len({paper for paper, _ in shapes}):
        out.append("the mocks do not have the same parts")
    return out


def _test(db: Session, exam: Examination, scheme: int, title: str, about: str | None, parts: list[dict],
          minutes: int, **fields) -> MockTest:
    t = MockTest(slug=builder._slug(title), title=title, examination_id=exam.id, duration_minutes=minutes,
                 instructions=about, status=PublishStatus.DRAFT, **fields)
    t.sections = [MockTestSection(position=n, name=p["name"], marking_scheme_id=scheme, duration_minutes=p.get("minutes"))
                  for n, p in enumerate(parts)]
    db.add(t)
    db.flush()
    for section, p in zip(t.sections, parts):
        section.questions = [MockTestQuestion(mock_test_id=t.id, question_id=q, position=n, marks=1)
                             for n, q in enumerate(p["questions"])]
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
    short = exam.short_name
    patterns = {p.name: p for p in db.scalars(select(ExamPattern).where(
        ExamPattern.examination_id == exam.id, ExamPattern.is_active).order_by(ExamPattern.display_order))}
    main = list(patterns.values())[-1]  # the chapter tests keep the time and marking of the last (main) paper
    scheme = main.marking_scheme_id
    pace = main.duration_minutes / main.total_questions  # minutes for one question, as in the paper

    tests: list[MockTest] = []
    count: Counter = Counter()
    for paper, parts in _mocks(plan):
        if paper and paper not in patterns:
            raise SystemExit(f"No paper {paper} in {code}.")
        p = patterns[paper] if paper else main
        count[paper] += 1
        n, size = count[paper], sum(len(x["questions"]) for x in parts)
        name = f"{short} {paper}" if paper else short
        title = (f"{name} full mock test {n}" if size == p.total_questions
                 else f"{name} practice test {n}: {size} of {p.total_questions} questions")
        tests.append(_test(db, exam, p.marking_scheme_id, title, plan["about"][paper] if paper else plan["about"], parts,
                           math.ceil(size * p.duration_minutes / p.total_questions), kind=MockTestKind.FULL_LENGTH,
                           is_free=n == 1, exam_pattern_id=p.id if paper else None))
    for i, c in enumerate(plan["chapters"]):
        subject = db.scalar(select(Subject).where(Subject.code == c["subject"]))
        topic = c.get("topic") and db.scalar(select(Topic).where(
            Topic.subject_id == subject.id, Topic.name == c["topic"], Topic.parent_id.is_(None)))
        if c.get("topic") and topic is None:
            raise SystemExit(f"No topic {c['topic']} in {subject.code}.")
        name = topic.name if topic else subject.name
        for n, start in enumerate(range(0, len(c["questions"]), SIZE), 1):
            ids = c["questions"][start:start + SIZE]
            tests.append(_test(db, exam, scheme, f"{name}: test {n} ({short})", None,
                               [{"name": subject.name, "questions": ids}], 5 * math.ceil(len(ids) * pace / 5),
                               kind=MockTestKind.TOPIC_WISE if topic else MockTestKind.SUBJECT_WISE,
                               subject_id=subject.id, topic_id=topic.id if topic else None, is_free=i == 0 and n == 1))

    pack = TestSeries(slug=f"{code.lower().replace('_', '-')}-complete-pack", title=f"{short} complete pack",
                      examination_id=exam.id, price_paise=PRICE, validity_days=DAYS, is_free=False, is_active=True,
                      description=f"Every {short} test on the site for 1 year: full tests and chapter-wise tests, with "
                                  "solutions, result analysis and ranks. New tests published during the year are added "
                                  "to the pack at no extra cost.")
    db.add(pack)
    db.flush()
    db.add_all(TestSeriesItem(series_id=pack.id, mock_test_id=t.id, position=p) for p, t in enumerate(tests, 1))
    used = {mq.question_id for t in tests for s in t.sections for mq in s.questions}
    has = set(db.scalars(select(QuestionExamination.question_id).where(QuestionExamination.examination_id == exam.id)))
    db.add_all(QuestionExamination(question_id=q, examination_id=exam.id) for q in sorted(used - has))
    db.commit()
    return f"{code}: {len(tests)} tests open with {len(used)} questions; pack {pack.slug}."


def main(argv: list[str]) -> int:
    from app.core.db import SessionLocal
    plan = json.loads(Path(argv[1]).read_text())
    db = SessionLocal()
    try:
        if "--apply" in argv:
            print(apply(db, plan))
        else:
            for paper, m in _mocks(plan):
                print(f"{paper or 'mock'}:", ", ".join(f"{p['name']} {len(p['questions'])}" for p in m))
            for c in plan["chapters"]:
                print(f"{c['subject']} / {c.get('topic') or 'whole subject'}: {len(c['questions'])}")
            print("; ".join(wrong(db, plan)) or "Nothing wrong found.")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
