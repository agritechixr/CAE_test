"""The daily free GATE AG mock: each day one paid GATE AG full-length mock or previous-year paper is free for
everyone signed in, from 10:00 to midnight India time; the next day it is another one.

The tests take turns in a fixed order (by id), so the order never depends on who asks. An attempt started before
midnight may still be finished after it (as for any test whose access ends).
"""
from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core import clock
from app.models import Examination, MockTest, MockTestSection
from app.models.enums import MockTestKind, PublishStatus
from app.mocktests import engine

EXAM = "GATE_AG"
OPENS = time(10, 0)  # India time; open until midnight
KINDS = (MockTestKind.FULL_LENGTH, MockTestKind.PREVIOUS_YEAR)


def _ist():
    from app.practice import IST
    return IST


def today() -> date:
    return clock.now().astimezone(_ist()).date()


def window(day: date) -> tuple[datetime, datetime]:
    opens = datetime.combine(day, OPENS, tzinfo=_ist())
    return opens, datetime.combine(day + timedelta(days=1), time(0, 0), tzinfo=_ist())


def candidates(db: Session) -> list[MockTest]:
    """Paid GATE AG full mocks and previous-year papers that are open, in a fixed order."""
    rows = db.scalars(
        select(MockTest).join(Examination, Examination.id == MockTest.examination_id)
        .where(Examination.code == EXAM, Examination.is_active, MockTest.status == PublishStatus.PUBLISHED,
               MockTest.demo_of_id.is_(None), MockTest.is_free.is_(False), MockTest.kind.in_(KINDS))
        .options(selectinload(MockTest.sections).selectinload(MockTestSection.questions))
        .order_by(MockTest.id))
    return [t for t in rows if engine.is_open(t)]


def for_day(db: Session, day: date) -> MockTest | None:
    tests = candidates(db)
    return tests[day.toordinal() % len(tests)] if tests else None


def open_id(db: Session) -> int | None:
    """The id of today's free mock while it is open (10:00 to midnight), else None."""
    day = today()
    opens, closes = window(day)
    if not opens <= clock.now() < closes:
        return None
    t = for_day(db, day)
    return t.id if t else None


def open_now(db: Session, test: MockTest) -> bool:
    """Is this test today's free mock, and is it between 10:00 and midnight now?"""
    return not test.is_free and test.kind in KINDS and open_id(db) == test.id
