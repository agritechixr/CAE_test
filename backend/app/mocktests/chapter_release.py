"""A release of new questions: publish draft questions and put them into chapter tests of 30 (see rechapter.py).

  * A question goes to every exam it is tagged for whose syllabus covers its topic (app/mocktests/syllabus.py), under
    that exam's own chapter.
  * A chapter's short last tests that nobody has opened are remade together with the new questions, so a chapter
    keeps at most one short test.

    python -m app.mocktests.chapter_release plan   [--hold FILE]                 numbers only, changes nothing
    python -m app.mocktests.chapter_release build  MANIFEST.json [--hold FILE]   hidden drafts of the new tests
    python -m app.mocktests.chapter_release check  MANIFEST.json                 every question is where it should be
    python -m app.mocktests.chapter_release open   MANIFEST.json                 publish questions and tests
    python -m app.mocktests.chapter_release undo   MANIFEST.json                 the other way round

--hold: a text file of question codes to keep as drafts, one on each line. Take a database backup before build and open.
"""
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from sqlalchemy import func, insert, select, update
from sqlalchemy.orm import Session

from app.core import clock
from app.mocktests import builder, rechapter
from app.mocktests.rechapter import Item, arrange, contents, natural
from app.mocktests.syllabus import Syllabus
from app.models import (
    Attempt, Examination, ExaminationSubject, MarkingScheme, MockTest, MockTestQuestion, MockTestSection, Question,
    QuestionExamination, Subject, Topic,
)
from app.models.commerce import TestSeries, TestSeriesItem
from app.models.enums import MockTestKind, PublishStatus, QuestionStatus, QuestionType

# exam: (marking scheme, marks of an MCQ, marks of the other types, minutes for an MCQ, minutes for the others)
STYLE = {"ICAR_T3_T4": ("THIRD_NEGATIVE", 3, 3, 1.2, 2.0)}
DEFAULT_STYLE = ("GATE", 1, 2, 1.5, 2.75)
EXAMS = ("GATE_AG", "ICAR_PG", "ICAR_T3_T4", "BPSC_AE", "RPSC_AE", "UPPSC_AE")
# Sets filed under a broader topic: the name their tests carry.
PART = {"TMK": "Theory of Machines", "MDN": "Machine Design", "DST": "Design of Structures",
        "THE": "Thermodynamics and steam"}
# Sets an exam's syllabus does not ask for, though the topic they are filed under does.
LEAVE_OUT = {"RPSC_AE": {"MDN"}}


def plan(db: Session, hold: set[str]):
    """(tests as (title, items, fields), short tests they replace, ids of the questions used)."""
    syllabus = Syllabus(db)
    topics = dict(db.execute(select(Topic.id, Topic.name)).all())
    subject_of = dict(db.execute(select(Topic.id, Topic.subject_id)).all())
    schemes = dict(db.execute(select(MarkingScheme.code, MarkingScheme.id)).all())
    drafts = [q for q in db.execute(select(Question.id, Question.code, Question.topic_id, Question.subject_id, Question.type)
                                    .where(Question.status == QuestionStatus.DRAFT).order_by(Question.id)) if q.code not in hold]
    opened = set(db.scalars(select(Attempt.mock_test_id).distinct()))
    tests, replaced, used = [], [], set()
    for exam in db.scalars(select(Examination).where(Examination.code.in_(EXAMS)).order_by(Examination.id)):
        scheme, mcq, other, quick, slow = STYLE.get(exam.code, DEFAULT_STYLE)
        tagged = set(db.scalars(select(QuestionExamination.question_id).where(QuestionExamination.examination_id == exam.id)))
        target = syllabus.subject_target(list(db.scalars(
            select(ExaminationSubject.subject_id).where(ExaminationSubject.examination_id == exam.id))))
        chapters: dict[int, list[Item]] = defaultdict(list)
        for q in drafts:
            prefix = q.code.split("-")[0]
            root = target.group(q.topic_id, q.subject_id) if q.id in tagged else None
            if root is None or root not in topics or prefix in LEAVE_OUT.get(exam.code, ()):
                continue
            plain = q.type == QuestionType.MCQ
            chapters[root].append(Item(q.id, PART.get(prefix) or topics.get(q.topic_id), mcq if plain else other, None,
                                       quick if plain else slow, 0, (natural(q.code),)))
            used.add(q.id)
        size = func.count(MockTestQuestion.id)
        short = db.execute(
            select(MockTest.id, MockTest.topic_id, MockTest.title, MockTest.duration_minutes, size)
            .join(MockTestQuestion, MockTestQuestion.mock_test_id == MockTest.id)
            .join(MockTestSection, MockTestSection.id == MockTestQuestion.section_id)
            .where(MockTest.examination_id == exam.id, MockTest.kind == MockTestKind.TOPIC_WISE,
                   MockTest.status == PublishStatus.PUBLISHED, MockTest.exam_pattern_id.is_(None), ~MockTest.is_free, MockTest.paper.is_(None),
                   MockTest.title.regexp_match(r": test \d+ \("), MockTest.topic_id.in_(list(chapters)),
                   MockTestSection.marking_scheme_id == schemes[scheme])
            .group_by(MockTest.id).having(size < rechapter.SIZE)).all() if chapters else []
        gone = set()
        for t in short:
            if t.id in opened:
                continue
            gone.add(t.id)
            for r in db.execute(select(MockTestQuestion.question_id, MockTestQuestion.marks, Question.topic_id,
                                       MockTestQuestion.negative_marks_override, MockTestQuestion.position)
                                .join(Question, Question.id == MockTestQuestion.question_id)
                                .where(MockTestQuestion.mock_test_id == t.id)):
                chapters[t.topic_id].append(Item(r.question_id, topics.get(r.topic_id), r.marks,
                                                 r.negative_marks_override, t.duration_minutes / t[4], t.id,
                                                 (natural("0"), r.position)))
        replaced += sorted(gone)
        taken: dict[str, set[int]] = defaultdict(set)  # numbers in use, by name
        for tid, title in db.execute(select(MockTest.id, MockTest.title).where(
                MockTest.examination_id == exam.id, MockTest.status == PublishStatus.PUBLISHED)):
            if tid not in gone and (m := re.match(r"(.+): test (\d+) \(", title)):
                taken[m[1]].add(int(m[2]))
        for root in sorted(chapters, key=lambda r: natural(topics[r])):
            chapter = topics[root]
            for name, items in arrange(chapter, chapters[root]):
                n = 1
                while n in taken[name]:
                    n += 1
                taken[name].add(n)
                tests.append((f"{name}: test {n} ({exam.short_name})", items, dict(
                    examination_id=exam.id, subject_id=subject_of[root], topic_id=root, kind=MockTestKind.TOPIC_WISE,
                    duration_minutes=max(5, 5 * math.ceil(round(sum(i.minutes for i in items), 2) / 5)),
                    instructions=contents(chapter, items)), schemes[scheme], chapter))
    return tests, replaced, sorted(used)


def summary(db: Session, tests, replaced, used, hold) -> str:
    names = dict(db.execute(select(Examination.id, Examination.code)).all())
    n = Counter(names[t[2]["examination_id"]] for t in tests)
    sizes = Counter(len(t[1]) for t in tests)
    left = db.scalar(select(func.count()).select_from(Question).where(Question.status == QuestionStatus.DRAFT)) - len(used)
    return "\n".join([f"{len(tests)} new tests: " + ", ".join(f"{k} {v}" for k, v in n.items()),
                      f"with {rechapter.SIZE}: {sizes[rechapter.SIZE]}; shorter: {sum(v for k, v in sizes.items() if k < rechapter.SIZE)}; "
                      f"under 10: {sum(v for k, v in sizes.items() if k < 10)}",
                      f"{len(replaced)} short tests remade; {len(used)} draft questions used; "
                      f"{left} stay drafts ({len(hold)} on the hold list)"])


def build(db: Session, path: Path, hold: set[str]) -> str:
    if path.exists():
        raise SystemExit(f"{path} exists: already built.")
    tests, replaced, used = plan(db, hold)
    made = []
    for title, items, fields, scheme_id, chapter in tests:
        t = MockTest(slug=builder._slug(title), title=title, status=PublishStatus.DRAFT, is_free=False, **fields)
        s = MockTestSection(position=0, name=chapter, marking_scheme_id=scheme_id)
        t.sections.append(s)
        db.add(t)
        made.append((t, s, items))
    db.flush()
    if made:
        db.execute(insert(MockTestQuestion), [
            dict(mock_test_id=t.id, section_id=s.id, question_id=i.question_id, position=p, marks=i.marks,
                 negative_marks_override=i.override) for t, s, items in made for p, i in enumerate(items)])
    path.write_text(json.dumps({"built": clock.now().isoformat(), "opened": None, "new": [t.id for t, _, _ in made],
                                "old": replaced, "questions": used}))
    db.commit()
    return summary(db, tests, replaced, used, hold)


def _questions(db: Session, ids: list[int]) -> dict[int, list[int]]:
    out = defaultdict(list)
    for exam, q in db.execute(select(MockTest.examination_id, MockTestQuestion.question_id)
                              .join(MockTestQuestion, MockTestQuestion.mock_test_id == MockTest.id)
                              .where(MockTest.id.in_(ids))):
        out[exam].append(q)
    return out


def check(db: Session, path: Path) -> list[str]:
    m = json.loads(path.read_text())
    new, old, problems = _questions(db, m["new"]), _questions(db, m["old"]), []
    live = _questions(db, [i for i in db.scalars(select(MockTest.id).where(
        MockTest.status == PublishStatus.PUBLISHED, MockTest.paper.is_(None), MockTest.kind.in_(rechapter.CHAPTER_KINDS))) if i not in {*m["old"], *m["new"]}])
    for exam, qs in new.items():
        if twice := [q for q, n in Counter(qs).items() if n > 1]:
            problems.append(f"exam {exam}: {len(twice)} question(s) in two new tests")
        if again := set(qs) & set(live[exam]):
            problems.append(f"exam {exam}: {len(again)} question(s) already in another open chapter test")
        if odd := set(qs) - set(m["questions"]) - set(old[exam]):
            problems.append(f"exam {exam}: {len(odd)} unexpected question(s)")
    for exam, qs in old.items():
        if lost := set(qs) - set(new[exam]):
            problems.append(f"exam {exam}: {len(lost)} question(s) of remade tests lost")
    if missing := set(m["questions"]) - {q for qs in new.values() for q in qs}:
        problems.append(f"{len(missing)} question(s) in no test")
    big = db.execute(select(MockTestQuestion.mock_test_id).where(MockTestQuestion.mock_test_id.in_(m["new"]))
                     .group_by(MockTestQuestion.mock_test_id).having(func.count() > rechapter.SIZE)).all()
    if big:
        problems.append(f"{len(big)} test(s) over {rechapter.SIZE} questions")
    same = db.execute(select(MockTest.title).where(MockTest.id.not_in(m["old"]), (
        MockTest.status == PublishStatus.PUBLISHED) | MockTest.id.in_(m["new"])).group_by(MockTest.title, MockTest.examination_id)
        .having(func.count() > 1)).all()
    if same:
        problems.append(f"{len(same)} title(s) used twice, such as {same[0][0]}")
    return problems


def open_(db: Session, path: Path) -> str:
    """In one transaction: students see nothing until it is complete."""
    m = json.loads(path.read_text())
    if m["opened"]:
        raise SystemExit("Already open.")
    if problems := check(db, path):
        raise SystemExit("\n".join(problems))
    if set(m["old"]) & set(db.scalars(select(Attempt.mock_test_id).distinct())):
        raise SystemExit("A student has opened a test that was to be remade: discard the build and build again.")
    now = clock.now()
    db.execute(update(Question).where(Question.id.in_(m["questions"]), Question.status == QuestionStatus.DRAFT)
               .values(status=QuestionStatus.PUBLISHED, published_at=now))
    packs = defaultdict(list)
    for exam, series in db.execute(select(TestSeries.examination_id, TestSeries.id).where(TestSeries.is_active)):
        packs[exam].append(series)
    place = dict(db.execute(select(TestSeriesItem.series_id, func.max(TestSeriesItem.position))
                            .group_by(TestSeriesItem.series_id)).all())
    for test_id in m["new"]:
        t = db.get(MockTest, test_id)
        builder.change_status(db, t, "publish")
        for series in packs[t.examination_id]:
            place[series] = place.get(series, 0) + 1
            db.add(TestSeriesItem(series_id=series, mock_test_id=t.id, position=place[series]))
    db.execute(update(MockTest).where(MockTest.id.in_(m["old"])).values(status=PublishStatus.ARCHIVED))
    m["opened"] = now.isoformat()
    db.commit()
    path.write_text(json.dumps(m))
    return f"{len(m['questions'])} questions published, {len(m['new'])} tests open, {len(m['old'])} short tests archived."


def undo(db: Session, path: Path) -> str:
    """New tests nobody has opened are archived and the short tests come back. Questions stay published: they show
    only inside open tests and the daily quiz."""
    m = json.loads(path.read_text())
    if not m["opened"]:
        raise SystemExit("Not open yet.")
    opened = set(db.scalars(select(Attempt.mock_test_id).distinct()))
    new = [i for i in m["new"] if i not in opened]
    db.execute(update(MockTest).where(MockTest.id.in_(new)).values(status=PublishStatus.ARCHIVED))
    db.execute(update(MockTest).where(MockTest.id.in_(m["old"])).values(status=PublishStatus.PUBLISHED))
    db.commit()
    return f"{len(new)} new tests archived, {len(m['old'])} short tests open again."


def main(argv: list[str]) -> int:
    from app.core.db import SessionLocal
    args = argv[1:]
    hold: set[str] = set()
    if "--hold" in args:
        i = args.index("--hold")
        hold = {x.strip() for x in Path(args[i + 1]).read_text().splitlines() if x.strip()}
        del args[i:i + 2]
    if not args or args[0] not in ("plan", "build", "check", "open", "undo") or (args[0] != "plan" and len(args) < 2):
        print(__doc__)
        return 2
    db = SessionLocal()
    try:
        if args[0] == "plan":
            print(summary(db, *plan(db, hold), hold))
        elif args[0] == "build":
            print(build(db, Path(args[1]), hold))
        elif args[0] == "check":
            problems = check(db, Path(args[1]))
            print("\n".join(problems) or "All questions are in place.")
            return 1 if problems else 0
        else:
            print({"open": open_, "undo": undo}[args[0]](db, Path(args[1])))
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
