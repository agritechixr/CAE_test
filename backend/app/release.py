"""Monthly release: new tests open only on the 1st of each month at 10:00 (IST), so between releases students see no
change in the questions or the number of tests.

The rules (also in AGENTS.md):
  * New questions are loaded as drafts (set_loader without --publish): nobody sees them.
  * Before a release they are published and built into tests that are scheduled for the next 1st (release_at from
    next_release()). A published question appears to students only inside an open test, so this changes nothing
    early. Previous-year questions are the exception: they show on the PYQ pages and in the daily quiz as soon as
    they are published, so publish them on the release day itself.
  * Full mocks: +2 of each paper per exam per release when there are enough new questions for a full paper by the
    syllabus, otherwise +1. An exam whose date is known (app/promo.py FEATURED) gets all its mocks on the releases
    before the exam, shared out evenly.

    python -m app.release                    what opens at each coming release, and drafts waiting
    python -m app.release spread [--dry-run] move scheduled full mocks onto the 1sts (2 of each paper per release)
"""
import re
import sys
from collections import defaultdict
from datetime import date, datetime, time

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.models import Examination, MockTest, Question
from app.models.enums import MockTestKind, PublishStatus, QuestionStatus
from app.practice import IST

RELEASE_DAY, RELEASE_TIME = 1, time(10, 0)
PER_RELEASE = 2  # full mocks of each paper per release
SKIPPED = {date(2027, 1, 1)}  # months with no release: January 2027 opened early, on 27 December 2026


def release_on(day: date) -> datetime:
    return datetime.combine(day.replace(day=RELEASE_DAY), RELEASE_TIME, IST)


def next_release(now: datetime | None = None, after: int = 0) -> datetime:
    """The next release (the 1st at 10:00 IST still to come), or the one `after` months later."""
    now = (now or clock.now()).astimezone(IST)
    day = now.date().replace(day=1)
    while True:
        if day not in SKIPPED and now < release_on(day):
            if after == 0:
                return release_on(day)
            after -= 1
        day = date(day.year + day.month // 12, day.month % 12 + 1, 1)


def paper(title: str) -> str:
    """"BPSC AE Paper 1 full-length mock test 7" -> "BPSC AE Paper 1 full-length mock test": one series per paper."""
    return re.sub(r"\s*\d+\s*$", "", title)


def number(title: str) -> int:
    m = re.search(r"(\d+)\s*$", title)
    return int(m.group(1)) if m else 0


def exam_dates() -> dict[str, date]:
    from app.promo import FEATURED
    return {f.code: f.exam_on for f in FEATURED if f.exam_on}


def plan(tests: list[tuple[MockTest, str]], now: datetime | None = None) -> dict[int, datetime]:
    """New release time for each scheduled full mock: in title order within each paper, PER_RELEASE per release;
    for an exam with a known date, shared out over the releases before it."""
    now = now or clock.now()
    dates = exam_dates()
    papers: dict[tuple[str, str], list[MockTest]] = defaultdict(list)
    for t, code in tests:
        papers[(code, paper(t.title))].append(t)
    out = {}
    for (code, _), group in papers.items():
        group.sort(key=lambda t: (number(t.title), t.id))
        per = PER_RELEASE
        if code in dates:
            before = 0
            while next_release(now, before).date() <= dates[code]:
                before += 1
            if before:
                per = max(per, -(-len(group) // before))  # ceil: everything opens before the exam
        for i, t in enumerate(group):
            out[t.id] = next_release(now, i // per)
    return out


def scheduled_full_mocks(db: Session) -> list[tuple[MockTest, str]]:
    return [(t, c) for t, c in db.execute(
        select(MockTest, Examination.code).join(Examination, Examination.id == MockTest.examination_id)
        .where(MockTest.status == PublishStatus.PUBLISHED, MockTest.kind == MockTestKind.FULL_LENGTH,
               MockTest.release_at > clock.now(), MockTest.demo_of_id.is_(None)))]


def off_cycle(db: Session) -> list[MockTest]:
    """Scheduled tests that would open on a day other than a release day (to fix before they open)."""
    rows = db.scalars(select(MockTest).where(MockTest.status == PublishStatus.PUBLISHED,
                                             MockTest.release_at > clock.now()))
    return [t for t in rows if clock.aware(t.release_at).astimezone(IST).replace(tzinfo=None)
            != release_on(clock.aware(t.release_at).astimezone(IST).date()).replace(tzinfo=None)]


def report(db: Session) -> str:
    lines = []
    by_release: dict[datetime, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for t, code in db.execute(select(MockTest, Examination.short_name)
                              .join(Examination, Examination.id == MockTest.examination_id)
                              .where(MockTest.status == PublishStatus.PUBLISHED,
                                     MockTest.release_at > clock.now())):
        by_release[clock.aware(t.release_at).astimezone(IST)][f"{code} {t.kind.value}"] += 1
    lines.append(f"Next release: {next_release():%d %b %Y, %H:%M} IST")
    for when in sorted(by_release):
        items = ", ".join(f"{k} {n}" for k, n in sorted(by_release[when].items()))
        lines.append(f"  {when:%d %b %Y %H:%M}: {items}")
    bad = off_cycle(db)
    if bad:
        lines.append(f"  {len(bad)} scheduled test(s) open off the release day: run `spread` or fix them")
    prefix = func.substr(Question.code, 1, 4)
    drafts = db.execute(select(prefix, func.count())
                        .where(Question.status.in_([QuestionStatus.DRAFT, QuestionStatus.IN_REVIEW]))
                        .group_by(prefix).order_by(prefix)).all()
    lines.append("Draft questions waiting for a release: " + (", ".join(f"{p}… {n}" for p, n in drafts) or "none"))
    return "\n".join(lines)


def spread(db: Session, dry_run: bool = False) -> list[str]:
    tests = scheduled_full_mocks(db)
    new = plan(tests)
    changes = []
    for t, code in sorted(tests, key=lambda x: (new[x[0].id], x[1], x[0].title)):
        when = new[t.id]
        if clock.aware(t.release_at) != when:
            changes.append(f"{when:%d %b %Y}  {t.title}")
            if not dry_run:
                t.release_at = when
    if not dry_run:
        db.commit()
    return changes


def main(argv: list[str]) -> int:
    from app.core.db import SessionLocal
    db = SessionLocal()
    try:
        if len(argv) > 1 and argv[1] == "spread":
            dry = "--dry-run" in argv
            changes = spread(db, dry)
            print(("Would move" if dry else "Moved") + f" {len(changes)} full mocks:")
            print("\n".join(changes))
        print(report(db))
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
