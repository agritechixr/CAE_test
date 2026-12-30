"""Free for the first students: the first EARLY_FREE_STUDENTS students (100) get every paid exam pack free, each for
the pack's normal validity (365 days), with nothing to pay or type.

A place is taken the first time a student logs in while places are left (sign-up ends with a login by code, so a
new student gets it straight away). A student with a place also gets any pack added later, at their next login. A
pack the student already has active access to (for example one they bought) is left as it is. Admins and testers
open every test anyway and take no place.

    python -m app.commerce.early            how many places are taken and left
    python -m app.commerce.early backfill   give a place to students who signed up before the offer (oldest first)
"""
import sys
import uuid

from sqlalchemy import distinct, func, select, text
from sqlalchemy.orm import Session

from app.auth.csv_store import UserRecord
from app.commerce import service
from app.models import Entitlement, TestSeries
from app.models.enums import EntitlementSource

NOTE = "Free for the first students"


def taken(db: Session) -> int:
    return db.scalar(select(func.count(distinct(Entitlement.user_id))).where(Entitlement.note == NOTE)) or 0


def places_left(db: Session, total: int) -> int:
    return max(0, total - taken(db))


def has_place(db: Session, user_id: str) -> bool:
    return db.scalar(select(func.count()).select_from(Entitlement).where(
        Entitlement.user_id == uuid.UUID(user_id), Entitlement.note == NOTE)) > 0


def give(db: Session, user: UserRecord, total: int) -> list[str]:
    """Give the student a place if one is left (or they already have one): access to every paid pack they do not
    already have. Returns the packs given now (empty when nothing changed). The caller commits."""
    if user.role != "student" or total <= 0:
        return []
    if db.bind is not None and db.bind.dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(4150050)"))  # two sign-ups at once cannot take place 51
    if not has_place(db, user.id) and taken(db) >= total:
        return []
    packs = db.scalars(select(TestSeries).where(TestSeries.is_active, TestSeries.is_free.is_(False),
                                                TestSeries.price_paise > 0).order_by(TestSeries.id)).all()
    given = []
    for s in packs:
        e = db.scalar(select(Entitlement).where(Entitlement.user_id == uuid.UUID(user.id),
                                                Entitlement.series_id == s.id))
        if e is not None and (e.note == NOTE or service.active_entitlement(db, user.id, s.id)):
            continue  # already given once, or bought: left as it is
        service.grant(db, user.id, s, s.validity_days, EntitlementSource.FREE, note=NOTE)
        given.append(s.slug)
    return given


def main(argv: list[str]) -> int:
    from app.auth.csv_store import CsvUserStore
    from app.core.config import get_settings
    from app.core.db import SessionLocal
    settings = get_settings()
    total = settings.early_free_students
    db = SessionLocal()
    try:
        if len(argv) > 1 and argv[1] == "backfill":
            students = sorted((u for u in CsvUserStore(settings.users_csv_path).all()
                               if u.role == "student" and u.is_active), key=lambda u: u.created_at)
            for u in students:
                given = give(db, u, total)
                if given:
                    print(f"place given: account {u.id[:8]}… ({len(given)} packs)")
            db.commit()
        print(f"{taken(db)} of {total} places taken, {places_left(db, total)} left")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
