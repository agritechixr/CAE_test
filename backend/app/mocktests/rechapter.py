"""Chapter tests of one size: remake every chapter test with SIZE questions (one-time job, December 2026).

Old chapter tests had anything from 8 to 50 questions. This puts the same questions into new tests of SIZE:

  * In a chapter, each topic with SIZE questions or more gets its own tests ("Terraces and bunds: test 1"). What is
    left of every topic goes into the chapter's mixed tests. Only a chapter's last test can be shorter.
  * Tests that a student has opened, and tests with several sections (full Hindi papers), stay as they are. Their
    questions are not used again for the same exam.
  * Old tests are archived, not deleted, so `undo` can bring them back.

    python -m app.mocktests.rechapter plan                    numbers only, changes nothing
    python -m app.mocktests.rechapter build MANIFEST.json     make the new tests as drafts (students do not see them)
    python -m app.mocktests.rechapter discard MANIFEST.json   delete those drafts, to build again
    python -m app.mocktests.rechapter check MANIFEST.json     every question is in exactly one open test per exam
    python -m app.mocktests.rechapter switch MANIFEST.json    publish the new, archive the old, open the next release now
    python -m app.mocktests.rechapter undo MANIFEST.json      the other way round

Take a database backup before build and before switch.
"""
import json
import math
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.orm import Session

from app.core import clock
from app.models import (
    Attempt, Examination, MockTest, MockTestQuestion, MockTestSection, Question, Subject, Topic,
)
from app.models.commerce import TestSeriesItem
from app.models.enums import MockTestKind, PublishStatus, QuestionStatus
from app.mocktests import builder

SIZE = 30
SMALLEST = 10  # a chapter's last test is not smaller than this while the chapter has another test to share with
CHAPTER_KINDS = (MockTestKind.TOPIC_WISE, MockTestKind.SUBJECT_WISE)


@dataclass
class Item:
    question_id: int
    topic: str | None      # the question's own topic
    marks: object
    override: object
    minutes: float         # the time its old test gave to one question
    source: int            # the old test
    order: tuple           # old test's title, place in it: keeps questions on one thing together


@dataclass
class NewTest:
    name: str
    items: list[Item]
    key: tuple = ()
    free: bool = False
    fields: dict = field(default_factory=dict)


def natural(text: str) -> tuple:
    return tuple((0, int(p), "") if p.isdigit() else (1, 0, p.lower()) for p in re.split(r"(\d+)", text) if p)


def cut(items: list, size: int) -> list[list]:
    """Groups of `size`; the last one may be shorter."""
    return [items[i:i + size] for i in range(0, len(items), size)]


def arrange(chapter: str, items: list[Item]) -> list[tuple[str, list[Item]]]:
    """(name without number, questions) for every test of a chapter."""
    size = SIZE
    topics: dict[str, list[Item]] = defaultdict(list)
    for i in sorted(items, key=lambda i: i.order):
        topics[i.topic or chapter].append(i)
    full, rest = [], []
    for name in sorted(topics, key=natural):
        group = topics[name]
        keep = len(group) - len(group) % size
        full += [(name, g) for g in cut(group[:keep], size)]
        rest += group[keep:]
    label = f"{chapter}, mixed topics" if full or len(topics) > 1 else chapter
    mixed = [(label, g) for g in cut(rest, size)]
    if mixed and len(mixed[-1][1]) < SMALLEST and len(full) + len(mixed) > 1:  # share a very short last test
        _, short = mixed.pop()
        _, last = mixed.pop() if mixed else full.pop()
        both = last + short
        half = math.ceil(len(both) / 2)
        mixed += [(label, both[:half]), (label, both[half:])]
    # a mixed test that turned out to be on one topic carries that topic's name
    one = [(label if len({i.topic or chapter for i in g}) > 1 else g[0].topic or chapter, g) for _, g in mixed]
    return sorted(full + one, key=lambda t: (t[0] == label, natural(t[0]), -len(t[1])))


def contents(chapter: str, items: list[Item]) -> str | None:
    """What a mixed test is about, for its start page."""
    topics = Counter(i.topic or chapter for i in items)
    if len(topics) < 2:
        return None
    return "Topics in this test:\n\n" + "\n".join(f"- {name} ({n})" for name, n in topics.most_common())


def chapter_tests(db: Session) -> list[MockTest]:
    return list(db.scalars(select(MockTest).where(
        MockTest.kind.in_(CHAPTER_KINDS), MockTest.status == PublishStatus.PUBLISHED, MockTest.paper.is_(None), MockTest.demo_of_id.is_(None))))


def kept_ids(db: Session, tests: list[MockTest]) -> set[int]:
    """Tests left as they are: opened by a student, or with several sections."""
    opened = set(db.scalars(select(Attempt.mock_test_id).distinct()))
    several = set(db.scalars(select(MockTestSection.mock_test_id).group_by(MockTestSection.mock_test_id)
                             .having(func.count() > 1)))
    return {t.id for t in tests} & (opened | several)


def plan(db: Session) -> tuple[list[NewTest], list[MockTest], list[MockTest]]:
    """(new tests, old tests they replace, tests kept)."""
    tests = chapter_tests(db)
    keep = kept_ids(db, tests)
    old, kept = [t for t in tests if t.id not in keep], [t for t in tests if t.id in keep]
    exams = {e.id: e.short_name for e in db.scalars(select(Examination))}
    subjects = dict(db.execute(select(Subject.id, Subject.name)).all())
    topics = dict(db.execute(select(Topic.id, Topic.name)).all())
    scheme = dict(db.execute(select(MockTestSection.mock_test_id, MockTestSection.marking_scheme_id)).all())
    rows = defaultdict(list)
    for r in db.execute(select(MockTestQuestion.mock_test_id, MockTestQuestion.question_id, MockTestQuestion.position,
                               MockTestQuestion.marks, MockTestQuestion.negative_marks_override, Question.topic_id,
                               Question.status)
                        .join(Question, Question.id == MockTestQuestion.question_id)
                        .where(MockTestQuestion.mock_test_id.in_([t.id for t in tests]))):
        rows[r.mock_test_id].append(r)
    used: dict[int, set[int]] = defaultdict(set)
    for t in kept:
        used[t.examination_id] |= {r.question_id for r in rows[t.id]}

    chapters: dict[tuple, list[Item]] = defaultdict(list)
    for t in sorted(old, key=lambda t: (natural(t.title), t.id)):
        key = (t.examination_id, t.subject_id, t.topic_id, scheme[t.id], t.exam_pattern_id)
        for r in sorted(rows[t.id], key=lambda r: r.position):
            if r.question_id in used[t.examination_id] or r.status != QuestionStatus.PUBLISHED:
                continue
            used[t.examination_id].add(r.question_id)
            chapters[key].append(Item(r.question_id, topics.get(r.topic_id), r.marks, r.negative_marks_override,
                                      t.duration_minutes / len(rows[t.id]), t.id, (natural(t.title), r.position)))
    by_id = {t.id: t for t in old}
    now = clock.now()
    waiting = {t.id for t in old if t.release_at and clock.aware(t.release_at) > now}
    numbers: Counter = Counter()
    out = []
    for key in sorted(chapters, key=lambda k: (k[0], natural(topics.get(k[2]) or subjects.get(k[1]) or ""), str(k))):
        exam_id, subject_id, topic_id, scheme_id, pattern_id = key
        chapter = topics.get(topic_id) or subjects.get(subject_id) or "Chapter"
        for name, items in arrange(chapter, chapters[key]):
            numbers[(exam_id, name)] += 1
            fresh = sum(i.source in waiting for i in items) * 2 > len(items)
            before = [clock.aware(by_id[i.source].published_at) for i in items if by_id[i.source].published_at]
            out.append(NewTest(f"{name}: test {numbers[(exam_id, name)]} ({exams[exam_id]})", items, key, fields=dict(
                examination_id=exam_id, subject_id=subject_id, topic_id=topic_id, exam_pattern_id=pattern_id,
                kind=MockTestKind.TOPIC_WISE if topic_id else MockTestKind.SUBJECT_WISE,
                duration_minutes=max(5, 5 * math.ceil(round(sum(i.minutes for i in items), 2) / 5)),
                scheme_id=scheme_id, chapter=chapter, instructions=contents(chapter, items),
                # None: new this month. Otherwise the questions were already open: not announced as new.
                opened=None if fresh or not before else max(before).isoformat())))
    for t in old:  # an old free test's place is taken by the new test with most of its questions
        if t.is_free:
            mine = [n for n in out if n.fields["examination_id"] == t.examination_id and not n.free]
            best = max(mine, key=lambda n: sum(i.source == t.id for i in n.items), default=None)
            if best:
                best.free = True
    return out, old, kept


def summary(db: Session, new: list[NewTest], old: list[MockTest], kept: list[MockTest]) -> str:
    codes = dict(db.execute(select(Examination.id, Examination.code)).all())
    a, b, c = (Counter(codes[e] for e in ids) for ids in (
        [t.examination_id for t in old], [n.fields["examination_id"] for n in new], [t.examination_id for t in kept]))
    sizes = Counter(len(n.items) for n in new)
    lines = [f"{'exam':14}{'old':>6}{'new':>6}{'kept':>6}"]
    lines += [f"{x:14}{a[x]:6}{b[x]:6}{c[x]:6}" for x in sorted(set(a) | set(b) | set(c))]
    lines += [f"{'all':14}{len(old):6}{len(new):6}{len(kept):6}",
              f"with {SIZE}: {sizes[SIZE]}; 10-{SIZE - 1}: {sum(v for k, v in sizes.items() if 10 <= k < SIZE)}; "
              f"under 10: {sum(v for k, v in sizes.items() if k < 10)}; over {SIZE}: {sum(v for k, v in sizes.items() if k > SIZE)}",
              f"questions placed: {sum(k * v for k, v in sizes.items())}; free tests: {sum(n.free for n in new)}; "
              f"new this month: {sum(n.fields['opened'] is None for n in new)}"]
    return "\n".join(lines)


def build(db: Session, path: Path) -> str:
    if path.exists():
        raise SystemExit(f"{path} exists: the tests were already built.")
    new, old, kept = plan(db)
    if not new:
        raise SystemExit("There are no chapter tests to remake.")
    made = []
    for n in new:
        f = n.fields
        t = MockTest(slug=builder._slug(n.name), title=n.name, status=PublishStatus.DRAFT, is_free=n.free,
                     **{k: f[k] for k in ("examination_id", "subject_id", "topic_id", "exam_pattern_id", "kind",
                                          "duration_minutes", "instructions")})
        s = MockTestSection(position=0, name=f["chapter"], marking_scheme_id=f["scheme_id"])
        t.sections.append(s)
        db.add(t)
        made.append((t, s, n))
    db.flush()
    db.execute(insert(MockTestQuestion), [
        dict(mock_test_id=t.id, section_id=s.id, question_id=i.question_id, position=p, marks=i.marks,
             negative_marks_override=i.override) for t, s, n in made for p, i in enumerate(n.items)])
    manifest = {"built": clock.now().isoformat(), "switched": None, "old": [t.id for t in old],
                "kept": [t.id for t in kept], "new": [[t.id, n.fields["opened"]] for t, _, n in made], "mocks": {}}
    path.write_text(json.dumps(manifest))
    db.commit()
    return summary(db, new, old, kept)


def discard(db: Session, path: Path) -> str:
    """Delete the drafts of a build that was not switched to, to build again."""
    m = json.loads(path.read_text())
    if m["switched"]:
        raise SystemExit("Already switched: use undo.")
    ids = [i for i, _ in m["new"]]
    n = db.execute(delete(MockTest).where(MockTest.id.in_(ids), MockTest.status == PublishStatus.DRAFT)).rowcount
    db.commit()
    path.unlink()
    return f"{n} drafts deleted."


def check(db: Session, path: Path) -> list[str]:
    """Problems found; an empty list means every question is where it should be."""
    m = json.loads(path.read_text())
    new = [i for i, _ in m["new"]]

    def questions(ids):
        out = defaultdict(list)
        for start in range(0, len(ids), 500):
            for exam, q in db.execute(select(MockTest.examination_id, MockTestQuestion.question_id)
                                      .join(MockTestQuestion, MockTestQuestion.mock_test_id == MockTest.id)
                                      .where(MockTest.id.in_(ids[start:start + 500]))):
                out[exam].append(q)
        return out
    before, after, stay = questions(m["old"]), questions(new), questions(m["kept"])
    problems = []
    for exam in before:
        lost = set(before[exam]) - set(after[exam]) - set(stay[exam])
        extra = set(after[exam]) - set(before[exam])
        twice = [q for q, n in Counter(after[exam]).items() if n > 1]
        both = set(after[exam]) & set(stay[exam])
        for what, found in (("lost", lost), ("not from the old tests", extra), ("in two new tests", twice),
                            ("in a new and a kept test", both)):
            if found:
                problems.append(f"exam {exam}: {len(found)} question(s) {what}")
    big = db.execute(select(MockTestQuestion.mock_test_id, func.count()).where(MockTestQuestion.mock_test_id.in_(new))
                     .group_by(MockTestQuestion.mock_test_id).having(func.count() > SIZE)).all()
    if big:
        problems.append(f"{len(big)} new test(s) with more than {SIZE} questions")
    titles = db.execute(select(MockTest.title).where(MockTest.id.in_(new)).group_by(MockTest.title)
                        .having(func.count() > 1)).all()
    if titles:
        problems.append(f"{len(titles)} title(s) used twice")
    return problems


def switch(db: Session, path: Path, now: datetime | None = None) -> str:
    """All in one transaction: students see the old tests until it is complete."""
    m = json.loads(path.read_text())
    if m["switched"]:
        raise SystemExit("Already switched.")
    if problems := check(db, path):
        raise SystemExit("\n".join(problems))
    from app.release import next_release
    now = now or clock.now()
    opened = set(db.scalars(select(Attempt.mock_test_id).distinct()))
    old = [i for i in m["old"] if i not in opened]  # opened since the build: that test stays too
    packs = defaultdict(set)
    exam_of = dict(db.execute(select(MockTest.id, MockTest.examination_id)).all())
    for test_id, series_id in db.execute(select(TestSeriesItem.mock_test_id, TestSeriesItem.series_id)
                                         .where(TestSeriesItem.mock_test_id.in_(m["old"]))):
        packs[exam_of[test_id]].add(series_id)
    place = dict(db.execute(select(TestSeriesItem.series_id, func.max(TestSeriesItem.position))
                            .group_by(TestSeriesItem.series_id)).all())
    for test_id, was_open in m["new"]:
        t = db.get(MockTest, test_id)
        builder.change_status(db, t, "publish")
        if was_open:
            t.published_at = datetime.fromisoformat(was_open)
        for series_id in packs[t.examination_id]:
            place[series_id] += 1
            db.add(TestSeriesItem(series_id=series_id, mock_test_id=t.id, position=place[series_id]))
    db.execute(update(MockTest).where(MockTest.id.in_(old)).values(status=PublishStatus.ARCHIVED))
    release = min((clock.aware(x) for x in db.scalars(select(MockTest.release_at).where(
        MockTest.status == PublishStatus.PUBLISHED, MockTest.kind == MockTestKind.FULL_LENGTH,
        MockTest.release_at > now)) if clock.aware(x) < next_release(now)), default=None)
    mocks = [] if release is None else list(db.scalars(select(MockTest).where(
        MockTest.status == PublishStatus.PUBLISHED, MockTest.release_at == release)))
    for t in mocks:
        m["mocks"][str(t.id)] = clock.aware(t.release_at).isoformat()
        t.release_at = now
    m["archived"], m["switched"] = old, now.isoformat()
    db.commit()
    path.write_text(json.dumps(m))
    return f"{len(m['new'])} new tests open, {len(old)} old tests archived, {len(mocks)} full mocks opened."


def undo(db: Session, path: Path) -> str:
    m = json.loads(path.read_text())
    if not m["switched"]:
        raise SystemExit("Not switched yet.")
    opened = set(db.scalars(select(Attempt.mock_test_id).distinct()))
    new = [i for i, _ in m["new"] if i not in opened]
    db.execute(update(MockTest).where(MockTest.id.in_(new)).values(status=PublishStatus.ARCHIVED))
    db.execute(update(MockTest).where(MockTest.id.in_(m["archived"])).values(status=PublishStatus.PUBLISHED))
    for test_id, when in m["mocks"].items():
        if int(test_id) not in opened:
            db.get(MockTest, int(test_id)).release_at = datetime.fromisoformat(when)
    db.commit()
    return f"{len(new)} new tests archived, {len(m['archived'])} old tests open again."


def main(argv: list[str]) -> int:
    from app.core.db import SessionLocal
    if len(argv) < 2 or argv[1] not in ("plan", "build", "check", "switch", "undo", "discard") or (argv[1] != "plan" and len(argv) < 3):
        print(__doc__)
        return 2
    path = Path(argv[2]) if len(argv) > 2 else None
    db = SessionLocal()
    try:
        if argv[1] == "plan":
            print(summary(db, *plan(db)))
        elif argv[1] == "check":
            problems = check(db, path)
            print("\n".join(problems) or "All questions are in place.")
            return 1 if problems else 0
        else:
            print({"build": build, "switch": switch, "undo": undo, "discard": discard}[argv[1]](db, path))
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
