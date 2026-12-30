"""Exam notifications: the approved ones for the home page; reading, approving and adding them for admins."""
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.csv_store import UserRecord
from app.auth.deps import require_admin
from app import push
from app.core import clock
from app.core.db import get_db
from app.models import ExamNotice, NoticeSource
from app.models.notices import NOTICE_STATUSES
from app.notices import fetch
from app.notices.sources import BY_HAND, JOB_CODES
from app.schemas.notices import AdminNotice, NoticeChange, NoticeIn, NoticePage, PublicNotice, SourceHealth

router = APIRouter(tags=["exam notifications"])
HOME_LIMIT = 8
STALE_AFTER = timedelta(days=3)  # a source not read successfully for this long gets a warning
QUIET_FOR = timedelta(days=21)  # ... and one that keeps finding no links at all


@router.get("/notices", response_model=list[PublicNotice])
def public_notices(db: Session = Depends(get_db)):
    """Approved notifications for the home page: those about our exams first, then newest; project
    posts of the institutes come last; expired ones are left out."""
    today = clock.now().date()
    rows = db.scalars(select(ExamNotice).where(
        ExamNotice.status == "approved", or_(ExamNotice.show_until.is_(None), ExamNotice.show_until >= today))
        .order_by(ExamNotice.source.in_(JOB_CODES), ExamNotice.relevant.desc(), ExamNotice.published_on.desc().nulls_last(),
                  ExamNotice.found_at.desc()).limit(HOME_LIMIT))
    return [PublicNotice.model_validate(r, from_attributes=True) for r in rows]


@router.get("/notices/all", response_model=list[PublicNotice])
def all_public_notices(exam: str | None = Query(None, max_length=40), db: Session = Depends(get_db)):
    """Every approved notification (also past ones), newest first: the public notices pages."""
    query = select(ExamNotice).where(ExamNotice.status == "approved")
    if exam:
        query = query.where(ExamNotice.exam_code == exam.upper())
    rows = db.scalars(query.order_by(ExamNotice.published_on.desc().nulls_last(), ExamNotice.found_at.desc()).limit(300))
    return [PublicNotice.model_validate(r, from_attributes=True) for r in rows]


@router.get("/notices/{notice_id}", response_model=PublicNotice)
def public_notice(notice_id: int, db: Session = Depends(get_db)):
    """One approved notification (its own page). Pending and hidden ones are not found."""
    n = db.get(ExamNotice, notice_id)
    if n is None or n.status != "approved":
        raise HTTPException(404, detail="Notice not found.")
    return PublicNotice.model_validate(n, from_attributes=True)


def _health(db: Session) -> list[SourceHealth]:
    states = {s.code: s for s in db.scalars(select(NoticeSource))}
    now = clock.now()
    out = []
    for src in fetch.SOURCES:
        s = states.get(src.code)
        warning = None
        if s is None or s.last_run_at is None:
            warning = "Not read yet: press “Read websites now”."
        elif s.last_error:
            warning = f"Last read failed: {s.last_error}"
        elif s.last_ok_at is None or now - clock.aware(s.last_ok_at) > STALE_AFTER:
            warning = "Not read successfully for more than 3 days."
        elif s.last_found == 0:
            warning = "The page was read but no notice links were found: the website may have changed."
        out.append(SourceHealth(
            code=src.code, name=src.name, group=src.group, url=src.url, warning=warning,
            last_run_at=clock.aware(s.last_run_at) if s else None, last_ok_at=clock.aware(s.last_ok_at) if s else None,
            last_found=s.last_found if s else 0, last_new=s.last_new if s else 0, last_error=s.last_error if s else None))
    return out


@router.get("/admin/notices", response_model=NoticePage)
def list_notices(status: str = "pending", relevant_only: bool = False, page: int = Query(1, ge=1),
                 admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    if status not in NOTICE_STATUSES:
        raise HTTPException(422, "Unknown status.")
    query = select(ExamNotice).where(ExamNotice.status == status)
    if relevant_only:
        query = query.where(ExamNotice.relevant.is_(True))
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(ExamNotice.source.in_(JOB_CODES), ExamNotice.relevant.desc(), ExamNotice.published_on.desc().nulls_last(),
                                     ExamNotice.found_at.desc(), ExamNotice.id.desc())
                      .offset((page - 1) * 50).limit(50))
    counts = dict(db.execute(select(ExamNotice.status, func.count()).group_by(ExamNotice.status)).all())
    return NoticePage(items=[AdminNotice.model_validate(r, from_attributes=True) for r in rows], total=total,
                      counts={s: counts.get(s, 0) for s in NOTICE_STATUSES}, sources=_health(db),
                      by_hand=[{"name": n, "url": u} for n, u in BY_HAND])


@router.post("/admin/notices", response_model=AdminNotice, status_code=201)
def add_notice(body: NoticeIn, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    """A notification typed in by an admin: shown at once (the admin is the approval)."""
    now = clock.now()
    row = ExamNotice(source="manual", exam_code=body.exam_code or None, title=body.title.strip(), url=str(body.url),
                     status="approved", relevant=True, published_on=body.published_on or now.date(),
                     show_until=body.show_until, found_at=now, decided_at=now, decided_by=admin.id)
    db.add(row)
    push.enqueue(db, "notice", row.title, "/#notices", exam_code=row.exam_code)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A notification with this link already exists.")
    return AdminNotice.model_validate(row, from_attributes=True)


@router.patch("/admin/notices/{notice_id}", response_model=AdminNotice)
def change_notice(notice_id: int, body: NoticeChange, admin: UserRecord = Depends(require_admin),
                  db: Session = Depends(get_db)):
    row = db.get(ExamNotice, notice_id)
    if row is None:
        raise HTTPException(404, "Notification not found.")
    changes = body.model_dump(exclude_unset=True)
    if "title" in changes and changes["title"]:
        row.title = changes["title"].strip()
    for field in ("exam_code", "published_on", "show_until"):
        if field in changes:
            setattr(row, field, changes[field] or None)
    if body.status is not None and body.status != row.status:
        first_decision = row.decided_at is None  # a notice hidden and shown again is not news twice
        row.status, row.decided_at, row.decided_by = body.status, clock.now(), admin.id
        if row.status == "approved" and first_decision and row.source not in JOB_CODES:
            push.enqueue(db, "notice", row.title, "/#notices", exam_code=row.exam_code)
    db.commit()
    return AdminNotice.model_validate(row, from_attributes=True)


@router.post("/admin/notices/read", response_model=list[dict])
def read_now(admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    """Read the official websites now (the daily job does the same)."""
    return fetch.read_all(db)
