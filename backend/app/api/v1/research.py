"""Research and development: approved agriculture papers for everyone; finding, approving and adding for admins."""
from collections import Counter

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.v1.notices import STALE_AFTER
from app.auth.csv_store import UserRecord
from app.auth.deps import require_admin
from app.core import clock
from app.core.db import get_db
from app.models import NoticeSource, ResearchPaper
from app.models.research import PAPER_STATUSES, PAPER_TOPICS
from app.research import fetch
from app.schemas.notices import SourceHealth
from app.schemas.research import AdminPaper, AdminPaperPage, PaperChange, PaperIn, PublicPaper, ResearchPage

router = APIRouter(tags=["research"])
NEWEST_FIRST = (ResearchPaper.year.desc(), ResearchPaper.id.desc())


def _topic(value: str | None) -> str | None:
    if value is not None and value not in PAPER_TOPICS:
        raise HTTPException(422, "Unknown topic.")
    return value


@router.get("/research", response_model=ResearchPage)
def research(topic: str | None = Query(None, max_length=60), db: Session = Depends(get_db)):
    """Approved papers, featured ones first, then newest, optionally of one topic; and how many papers each topic has."""
    approved = select(ResearchPaper).where(ResearchPaper.status == "approved")
    per_topic = Counter(db.scalars(select(ResearchPaper.topic).where(ResearchPaper.status == "approved")))
    topics = [{"topic": t, "count": per_topic[t]} for t in PAPER_TOPICS if per_topic[t]]
    if topic:
        approved = approved.where(ResearchPaper.topic == _topic(topic))
    rows = db.scalars(approved.order_by(ResearchPaper.featured.desc(), *NEWEST_FIRST).limit(300))
    return ResearchPage(topics=topics, items=[PublicPaper.model_validate(r, from_attributes=True) for r in rows])


@router.get("/research/featured", response_model=list[PublicPaper])
def featured(limit: int = Query(6, ge=1, le=12), db: Session = Depends(get_db)):
    """For the home page: featured papers first, then the newest approved ones."""
    rows = db.scalars(select(ResearchPaper).where(ResearchPaper.status == "approved")
                      .order_by(ResearchPaper.featured.desc(), *NEWEST_FIRST).limit(limit))
    return [PublicPaper.model_validate(r, from_attributes=True) for r in rows]


def _health(db: Session) -> list[SourceHealth]:
    s = db.get(NoticeSource, fetch.HEALTH_CODE)
    warning = None
    if s is None or s.last_run_at is None:
        warning = "Not searched yet: press “Search arXiv now”."
    elif s.last_error:
        warning = f"Last search failed: {s.last_error}"
    elif s.last_ok_at is None or clock.now() - clock.aware(s.last_ok_at) > fetch.INTERVAL + STALE_AFTER:
        warning = f"Not searched successfully for more than {(fetch.INTERVAL + STALE_AFTER).days} days."
    name = fetch.NAME + (f" · every {fetch.INTERVAL.days} days, next on "
                         f"{(clock.aware(s.last_ok_at) + fetch.INTERVAL).date():%d %b %Y}" if s and s.last_ok_at else "")
    return [SourceHealth(code="arxiv", name=name, url="https://arxiv.org", warning=warning,
                         last_run_at=clock.aware(s.last_run_at) if s else None,
                         last_ok_at=clock.aware(s.last_ok_at) if s else None, last_found=s.last_found if s else 0,
                         last_new=s.last_new if s else 0, last_error=s.last_error if s else None)]


@router.get("/admin/research", response_model=AdminPaperPage)
def list_papers(status: str = "pending", page: int = Query(1, ge=1), admin: UserRecord = Depends(require_admin),
                db: Session = Depends(get_db)):
    if status not in PAPER_STATUSES:
        raise HTTPException(422, "Unknown status.")
    query = select(ResearchPaper).where(ResearchPaper.status == status)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(ResearchPaper.featured.desc(), *NEWEST_FIRST).offset((page - 1) * 50).limit(50))
    counts = dict(db.execute(select(ResearchPaper.status, func.count()).group_by(ResearchPaper.status)).all())
    return AdminPaperPage(items=[AdminPaper.model_validate(r, from_attributes=True) for r in rows], total=total,
                          counts={s: counts.get(s, 0) for s in PAPER_STATUSES}, sources=_health(db),
                          topics=list(PAPER_TOPICS))


@router.post("/admin/research", response_model=AdminPaper, status_code=201)
def add_paper(body: PaperIn, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    """A paper typed in by an admin: shown at once."""
    now = clock.now()
    row = ResearchPaper(source="manual", title=body.title.strip(), authors=body.authors.strip(),
                        venue=(body.venue or "").strip() or None, year=body.year, url=str(body.url),
                        topic=_topic(body.topic), summary=(body.summary or "").strip() or None, featured=body.featured,
                        status="approved", found_at=now, decided_at=now, decided_by=admin.id)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A paper with this link already exists.")
    return AdminPaper.model_validate(row, from_attributes=True)


@router.patch("/admin/research/{paper_id}", response_model=AdminPaper)
def change_paper(paper_id: int, body: PaperChange, admin: UserRecord = Depends(require_admin),
                 db: Session = Depends(get_db)):
    row = db.get(ResearchPaper, paper_id)
    if row is None:
        raise HTTPException(404, "Paper not found.")
    changes = body.model_dump(exclude_unset=True)
    if changes.get("title"):
        row.title = changes["title"].strip()
    if changes.get("topic"):
        row.topic = _topic(changes["topic"])
    if "summary" in changes:
        row.summary = (changes["summary"] or "").strip() or None
    if changes.get("featured") is not None:
        row.featured = changes["featured"]
    if body.status is not None and body.status != row.status:
        row.status, row.decided_at, row.decided_by = body.status, clock.now(), admin.id
    db.commit()
    return AdminPaper.model_validate(row, from_attributes=True)


@router.post("/admin/research/read", response_model=dict)
def search_now(admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    """Search arXiv now, whenever it was last searched (the daily job searches every 14 days)."""
    return fetch.read(db, force=True)
