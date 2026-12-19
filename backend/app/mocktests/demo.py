"""Free tests: what a student can take without paying.

Since December 2026 each exam has **one complete free test in each section** of the site (previous-year
papers, full-length mocks, topic/subject tests), taken after logging in; every other test is in the
exam's pack. Choose them from the command line:

    python -m app.mocktests.demo --one-free-per-section   # newest PYQ, first full mock, first topic test
    add --dry-run to see what would change; an admin can change the choice with each test's "Free" box.

The older short demos are below. A demo is an ordinary published, free test linked to its full test by ``demo_of_id``. Its questions
are copied from the full test's frozen copies (snapshots), spread over the sections and through
each section, with the same marks and marking. Time is cut in proportion, rounded up to 5 minutes.

Set up every test from the command line:

    python -m app.mocktests.demo --retire-demos     # archive every short demo (attempts and results stay)
    python -m app.mocktests.demo --all              # make (or refresh) a demo for every published test
    python -m app.mocktests.demo --all --paid       # ... and make the full tests paid
    python -m app.mocktests.demo --packs 1999       # one pack (test series) per exam with all its full tests
    add --dry-run to see what would change.
"""
import argparse
import math
import re
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core import clock
from app.models import Attempt, Examination, MockTest, MockTestQuestion, MockTestSection
from app.models.commerce import TestSeries, TestSeriesItem
from app.models.enums import MockTestKind, PublishStatus
from app.mocktests import engine
from app.schemas.mocktests import DemoInfo

FULL_DEMO = 20   # previous-year papers and full-length mocks
SHORT_DEMO = 10  # subject- and topic-wise tests, which have only 25-30 questions
DEMO_SUFFIX = " (free demo)"


def demo_size(test: MockTest) -> int:
    return SHORT_DEMO if test.kind in (MockTestKind.TOPIC_WISE, MockTestKind.SUBJECT_WISE) else FULL_DEMO


def _share(counts: list[int], n: int) -> list[int]:
    """Split n questions over sections in proportion to their size (largest remainder)."""
    total = sum(counts)
    exact = [c * n / total for c in counts]
    out = [min(c, math.floor(e)) for c, e in zip(counts, exact)]
    order = sorted(range(len(counts)), key=lambda i: exact[i] - math.floor(exact[i]), reverse=True)
    while sum(out) < n:
        for i in order:
            if sum(out) < n and out[i] < counts[i]:
                out[i] += 1
    return out


def pick(test: MockTest, n: int) -> list[tuple[MockTestSection, list[MockTestQuestion]]]:
    """n questions spread over the sections and evenly through each one (same choice every time)."""
    sections = [s for s in test.sections if s.questions]
    shares = _share([len(s.questions) for s in sections], n)
    out = []
    for s, k in zip(sections, shares):
        if k:
            qs = s.questions
            out.append((s, [qs[math.floor((i + 0.5) * len(qs) / k)] for i in range(k)]))
    return out


def demo_of(db: Session, test: MockTest) -> MockTest | None:
    return db.scalar(select(MockTest).where(MockTest.demo_of_id == test.id))


def _has_attempts(db: Session, test: MockTest) -> bool:
    return db.scalar(select(Attempt.id).where(Attempt.mock_test_id == test.id).limit(1)) is not None


def _slug(test: MockTest) -> str:
    return re.sub(r"-[0-9a-f]{6}$", "", test.slug)[:150] + "-demo"


def make_demo(db: Session, test: MockTest, size: int | None = None) -> MockTest | None:
    """Create or refresh the free demo of a published test. None if the test is too small to need one.

    A demo students have already taken is left as it is, so their results stay valid.
    """
    if test.demo_of_id is not None or test.status != PublishStatus.PUBLISHED:
        return None
    total = sum(len(s.questions) for s in test.sections)
    n = size or demo_size(test)
    if total <= n:
        return None
    demo = demo_of(db, test)
    if demo is not None and _has_attempts(db, demo):
        return demo
    if demo is None:
        slug = _slug(test)
        if db.scalar(select(MockTest.id).where(MockTest.slug == slug)):
            slug = f"{slug}-{test.id}"
        demo = MockTest(slug=slug, demo_of_id=test.id)
        db.add(demo)
    else:
        demo.sections.clear()
        db.flush()
    chosen = pick(test, n)
    demo.title = test.title[: 300 - len(DEMO_SUFFIX)] + DEMO_SUFFIX
    demo.examination_id, demo.exam_pattern_id, demo.kind = test.examination_id, test.exam_pattern_id, test.kind
    demo.subject_id, demo.topic_id, demo.pyq_year = test.subject_id, test.topic_id, test.pyq_year
    demo.paper = test.paper
    demo.duration_minutes = max(5, math.ceil(test.duration_minutes * n / total / 5) * 5)
    note = (f"**Free demo:** {n} of the {total} questions of the full test, in {demo.duration_minutes} minutes. "
            "Unlock the full test to attempt every question.")
    demo.instructions = note + (f"\n\n{test.instructions}" if test.instructions else "")
    demo.is_free, demo.status = True, PublishStatus.PUBLISHED
    demo.release_at, demo.answer_key_release_at = None, None
    demo.published_at = clock.now()
    demo.created_by_id = test.created_by_id
    db.flush()  # the demo's id, which every copied question needs
    for position, (section, questions) in enumerate(chosen):
        copy = MockTestSection(position=position, name=section.name, marking_scheme_id=section.marking_scheme_id,
                               duration_minutes=None)
        copy.questions = [MockTestQuestion(mock_test_id=demo.id, question_id=mq.question_id, position=i,
                                           marks=mq.marks, negative_marks_override=mq.negative_marks_override,
                                           snapshot=mq.snapshot)
                          for i, mq in enumerate(questions)]
        demo.sections.append(copy)
    db.flush()
    return demo


def info(test: MockTest) -> DemoInfo:
    return DemoInfo(slug=test.slug, title=test.title, question_count=sum(len(s.questions) for s in test.sections),
                    duration_minutes=test.duration_minutes)


def open_demos(db: Session, test_ids: list[int]) -> dict[int, DemoInfo]:
    """Full test id -> its published, released demo."""
    if not test_ids:
        return {}
    demos = db.scalars(select(MockTest).where(MockTest.demo_of_id.in_(test_ids))
                       .options(selectinload(MockTest.sections).selectinload(MockTestSection.questions)))
    return {d.demo_of_id: info(d) for d in demos if engine.is_open(d)}


def retire_demo(db: Session, test: MockTest) -> None:
    """The full test was archived or taken back to draft: its demo goes too."""
    demo = demo_of(db, test)
    if demo is not None and demo.status == PublishStatus.PUBLISHED:
        demo.status = PublishStatus.ARCHIVED


def full_tests(db: Session) -> list[MockTest]:
    """Published tests that are not demos, with their sections and questions."""
    return list(db.scalars(select(MockTest).where(MockTest.status == PublishStatus.PUBLISHED,
                                                  MockTest.demo_of_id.is_(None))
                           .options(selectinload(MockTest.sections).selectinload(MockTestSection.questions))
                           .order_by(MockTest.examination_id, MockTest.id)))


def sync_packs(db: Session, price_rupees: int, validity_days: int = 365) -> list[tuple[TestSeries, int]]:
    """One pack per exam ("<exam> complete pack") holding every published full test of that exam.

    Existing packs keep their price, validity and title (change those in Admin -> Test series);
    only their list of tests is brought up to date. New packs get the given price.
    """
    by_exam: dict[int, list[MockTest]] = {}
    for t in full_tests(db):
        by_exam.setdefault(t.examination_id, []).append(t)
    out = []
    for exam_id, tests in by_exam.items():
        exam = db.get(Examination, exam_id)
        slug = f"{exam.code.lower().replace('_', '-')}-complete-pack"
        pack = db.scalar(select(TestSeries).where(TestSeries.slug == slug))
        if pack is None:
            pack = TestSeries(slug=slug, title=f"{exam.short_name} complete pack", examination_id=exam_id,
                              price_paise=price_rupees * 100, validity_days=validity_days, is_free=False,
                              is_active=True,
                              description=f"Every {exam.short_name} test on the site: previous-year papers, "
                                          "full-length mock tests and topic-wise tests, with solutions and "
                                          "analysis. New tests are added to the pack as they are published.")
            db.add(pack)
            db.flush()
        have = {i.mock_test_id for i in pack.items}
        # Previous-year papers newest first, then full-length mocks, then subject/topic tests.
        order = {MockTestKind.PREVIOUS_YEAR: 0, MockTestKind.FULL_LENGTH: 1, MockTestKind.SUBJECT_WISE: 2,
                 MockTestKind.TOPIC_WISE: 3}
        tests.sort(key=lambda t: (order.get(t.kind, 9), -(t.pyq_year or 0), t.title))
        added = 0
        for t in tests:
            if t.id not in have:
                pack.items.append(TestSeriesItem(mock_test_id=t.id, position=len(pack.items)))
                added += 1
        out.append((pack, added))
    db.flush()
    return out


SECTIONS = {MockTestKind.PREVIOUS_YEAR: "previous_year", MockTestKind.FULL_LENGTH: "full_length",
            MockTestKind.SUBJECT_WISE: "topic", MockTestKind.TOPIC_WISE: "topic"}


def section_of(test: MockTest) -> str:
    return SECTIONS.get(test.kind, "topic")


def choose_free(tests: list[MockTest]) -> dict[tuple[int, str], MockTest]:
    """(exam id, section) -> the one test to give free: the newest previous-year paper, else the first test."""
    out: dict[tuple[int, str], MockTest] = {}
    for t in sorted(tests, key=lambda t: (-(t.pyq_year or 0), t.id)):
        out.setdefault((t.examination_id, section_of(t)), t)
    return out


def one_free_per_section(db: Session) -> list[tuple[MockTest, bool]]:
    """Make exactly one test per exam and section free, the rest paid. Returns (test, now free) for changes."""
    tests = full_tests(db)
    free = {t.id for t in choose_free(tests).values()}
    changed = []
    for t in tests:
        want = t.id in free
        if t.is_free != want:
            t.is_free = want
            changed.append((t, want))
    db.flush()
    return changed


def retire_all_demos(db: Session) -> int:
    """Archive every published short demo: students keep their results, nobody can start one again."""
    demos = list(db.scalars(select(MockTest).where(MockTest.demo_of_id.is_not(None),
                                                   MockTest.status == PublishStatus.PUBLISHED)))
    for d in demos:
        d.status = PublishStatus.ARCHIVED
    db.flush()
    return len(demos)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--one-free-per-section", action="store_true",
                        help="per exam, one free test in each section (PYQ, full mock, topic); the rest paid")
    parser.add_argument("--retire-demos", action="store_true", help="archive every short demo test")
    parser.add_argument("--all", action="store_true", help="make or refresh a demo for every published test")
    parser.add_argument("--paid", action="store_true", help="make every full test that has a demo paid")
    parser.add_argument("--packs", type=int, metavar="RUPEES", help="create/update one pack per exam at this price")
    parser.add_argument("--validity", type=int, default=365, help="pack validity in days (new packs)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if not (args.all or args.paid or args.packs or args.one_free_per_section or args.retire_demos):
        parser.error("nothing to do: give --one-free-per-section, --retire-demos, --all, --paid and/or --packs")

    from app.core.db import SessionLocal
    db = SessionLocal()
    try:
        tests = full_tests(db)
        if args.retire_demos:
            print(f"{retire_all_demos(db)} short demo(s) archived.")
        if args.one_free_per_section:
            for t, now_free in one_free_per_section(db):
                print(f"{'free' if now_free else 'paid':5} {t.title}")
            for (exam_id, section), t in sorted(choose_free(tests).items()):
                print(f"  free {section:14} {db.get(Examination, exam_id).code:12} {t.title}")
        if args.all:
            for t in tests:
                demo = make_demo(db, t)
                n = sum(len(s.questions) for s in demo.sections) if demo else 0
                print(f"{'demo' if demo else 'no demo (small test)':22} {n:3} q  {t.title}")
        if args.paid:
            made = 0
            for t in tests:
                if t.is_free and demo_of(db, t) is not None:
                    t.is_free = False
                    made += 1
            print(f"{made} full test(s) made paid.")
        if args.packs:
            for pack, added in sync_packs(db, args.packs, args.validity):
                print(f"pack {pack.title!r}: Rs {Decimal(pack.price_paise) / 100:.0f}, {len(pack.items)} tests "
                      f"({added} added), {'on sale' if pack.is_active else 'not on sale'}")
        if args.dry_run:
            db.rollback()
            print("Dry run: nothing saved.")
        else:
            db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    main()
