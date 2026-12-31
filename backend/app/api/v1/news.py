"""Agriculture current affairs: approved news by month for everyone; reading, approving and adding for admins."""
import re
from collections import Counter
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import extract, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.v1.notices import QUIET_FOR, STALE_AFTER
from app.auth.csv_store import UserRecord
from app.auth.deps import require_admin
from app.core import clock
from app.core.db import get_db
from app.models import NewsItem, NoticeSource
from app.models.news import NEWS_CATEGORIES, NEWS_STATUSES
from app.news import fetch, issues
from app.practice import today
from app.schemas.news import (
    AdminNews, AdminNewsPage, NewsChange, NewsIn, NewsIssue, NewsIssuePage, NewsIssues, NewsMonth, NewsMonthPage, PublicNews,
)
from app.schemas.notices import SourceHealth

router = APIRouter(tags=["current affairs"])
MONTH = re.compile(r"^(20\d\d)-(0[1-9]|1[0-2])$")


def _public(row: NewsItem, cls=PublicNews):
    return cls.model_validate({**{c: getattr(row, c) for c in cls.model_fields if c != "source_name"},
                               "source_name": fetch.NAMES.get(row.source, row.source)})


def _category(value: str | None) -> str | None:
    if value and value not in NEWS_CATEGORIES:
        raise HTTPException(422, "Unknown category.")
    return value or None


@router.get("/current-affairs", response_model=NewsMonthPage)
def current_affairs(month: str | None = Query(None, max_length=7), db: Session = Depends(get_db)):
    """Approved news of one month (default: the latest month that has any), and the months there are."""
    per_month = Counter(d.strftime("%Y-%m") for d in db.scalars(
        select(NewsItem.news_date).where(NewsItem.status == "approved")))
    months = [NewsMonth(month=m, count=per_month[m]) for m in sorted(per_month, reverse=True)]
    if month is None:
        month = months[0].month if months else None
    elif not MONTH.match(month):
        raise HTTPException(422, "Month must look like 2026-12.")
    items: list[PublicNews] = []
    if month:
        y, m = map(int, month.split("-"))
        rows = db.scalars(select(NewsItem).where(
            NewsItem.status == "approved", extract("year", NewsItem.news_date) == y,
            extract("month", NewsItem.news_date) == m).order_by(NewsItem.news_date.desc(), NewsItem.id.desc()))
        items = [_public(r) for r in rows]
    return NewsMonthPage(month=month, months=months, items=items)


@router.get("/current-affairs/latest", response_model=list[PublicNews])
def latest_news(limit: int = Query(5, ge=1, le=10), db: Session = Depends(get_db)):
    """The newest approved news, for the home page's daily feed."""
    rows = db.scalars(select(NewsItem).where(NewsItem.status == "approved")
                      .order_by(NewsItem.news_date.desc(), NewsItem.id.desc()).limit(limit))
    return [_public(r) for r in rows]


def _issue(row: tuple[date, date, int]) -> NewsIssue:
    return NewsIssue(first=row[0], last=row[1], count=row[2])


@router.get("/current-affairs/issues", response_model=NewsIssues)
def list_issues(db: Session = Depends(get_db)):
    """The daily, weekly and monthly issues that are out, newest first."""
    return NewsIssues(**{kind: [_issue(r) for r in rows] for kind, rows in issues.issues(db, today()).items()})


@router.get("/current-affairs/issues/{kind}", response_model=NewsIssuePage)
def one_issue(kind: Literal["daily", "weekly", "monthly"], first: date | None = None, db: Session = Depends(get_db)):
    """One issue with its news: the one that begins on `first`, or the newest."""
    out = issues.issues(db, today())[kind]
    row = next((r for r in out if first is None or r[0] == first), None)
    if row is None:
        raise HTTPException(404, "This issue is not out.")
    return NewsIssuePage(**_issue(row).model_dump(), kind=kind, others=[_issue(r) for r in out if r != row],
                         items=[_public(n) for n in issues.items(db, row[0], row[1])])


def _health(db: Session) -> list[SourceHealth]:
    states = {s.code: s for s in db.scalars(select(NoticeSource).where(NoticeSource.code.like(f"{fetch.HEALTH_PREFIX}%")))}
    now = clock.now()
    out = []
    for src in fetch.SOURCES:
        s = states.get(fetch.HEALTH_PREFIX + src.code)
        warning = None
        if s is None or s.last_run_at is None:
            warning = "Not read yet: press “Read the websites now”."
        elif s.last_error:
            warning = f"Last read failed: {s.last_error}"
        elif s.last_ok_at is None or now - clock.aware(s.last_ok_at) > STALE_AFTER:
            warning = "Not read successfully for more than 3 days."
        elif s.last_found == 0 and now - clock.aware(s.last_run_at) < QUIET_FOR:
            warning = "The page was read but no news links were found: the website may have changed."
        out.append(SourceHealth(
            code=src.code, name=src.name, url=src.url, warning=warning,
            last_run_at=clock.aware(s.last_run_at) if s else None, last_ok_at=clock.aware(s.last_ok_at) if s else None,
            last_found=s.last_found if s else 0, last_new=s.last_new if s else 0, last_error=s.last_error if s else None))
    return out


@router.get("/admin/current-affairs", response_model=AdminNewsPage)
def list_news(status: str = "pending", page: int = Query(1, ge=1), admin: UserRecord = Depends(require_admin),
              db: Session = Depends(get_db)):
    if status not in NEWS_STATUSES:
        raise HTTPException(422, "Unknown status.")
    query = select(NewsItem).where(NewsItem.status == status)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(NewsItem.news_date.desc(), NewsItem.id.desc()).offset((page - 1) * 50).limit(50))
    counts = dict(db.execute(select(NewsItem.status, func.count()).group_by(NewsItem.status)).all())
    return AdminNewsPage(items=[_public(r, AdminNews) for r in rows], total=total,
                         counts={s: counts.get(s, 0) for s in NEWS_STATUSES}, sources=_health(db),
                         categories=list(NEWS_CATEGORIES))


@router.post("/admin/current-affairs", response_model=AdminNews, status_code=201)
def add_news(body: NewsIn, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    """An item typed in by an admin (PIB, the Department of Agriculture, newspapers): shown at once."""
    now = clock.now()
    row = NewsItem(source="manual", title=body.title.strip(), url=str(body.url),
                   summary=(body.summary or "").strip() or None, category=_category(body.category),
                   status="approved", news_date=body.news_date or now.date(), found_at=now, decided_at=now,
                   decided_by=admin.id)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An item with this link already exists.")
    return _public(row, AdminNews)


@router.patch("/admin/current-affairs/{item_id}", response_model=AdminNews)
def change_news(item_id: int, body: NewsChange, admin: UserRecord = Depends(require_admin),
                db: Session = Depends(get_db)):
    row = db.get(NewsItem, item_id)
    if row is None:
        raise HTTPException(404, "Item not found.")
    changes = body.model_dump(exclude_unset=True)
    if changes.get("title"):
        row.title = changes["title"].strip()
    if "summary" in changes:
        row.summary = (changes["summary"] or "").strip() or None
    if "category" in changes:
        row.category = _category(changes["category"])
    if changes.get("news_date"):
        row.news_date = changes["news_date"]
    if body.status is not None and body.status != row.status:
        row.status, row.decided_at, row.decided_by = body.status, clock.now(), admin.id
    db.commit()
    return _public(row, AdminNews)


@router.post("/admin/current-affairs/read", response_model=list[dict])
def read_now(admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    """Read the news websites now (the daily job does the same)."""
    return fetch.read_all(db)
