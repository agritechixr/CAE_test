"""Visitor tracking (public) and the owner's Overview and People pages (owner only)."""
import csv
import io
import random
import re
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.auth.csv_store import CsvUserStore, UserRecord
from app.auth.deps import get_optional_user, get_user_store, require_admin, require_owner
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.models import PageView
from app.owner import journey, leaderboard, stats, traffic

router = APIRouter(tags=["owner"])

BOTS = re.compile(r"bot|crawl|spider|slurp|headless|preview|lighthouse|facebookexternalhit|curl|wget|python|httpx|"
                  r"go-http|java/|okhttp|scrapy|monitor|uptime", re.I)
KEEP_DAYS = 400


class TrackIn(BaseModel):
    visitor_id: str = Field(min_length=8, max_length=40, pattern=r"^[A-Za-z0-9-]+$")
    path: str = Field(min_length=1, max_length=500)
    referrer: str | None = Field(default=None, max_length=1000)
    utm_source: str | None = Field(default=None, max_length=200)


def device_of(ua: str) -> str:
    if re.search(r"iPad|Tablet|PlayBook|Silk", ua) or (re.search(r"Android", ua) and not re.search(r"Mobile", ua)):
        return "tablet"
    return "phone" if re.search(r"Mobi|iPhone|Android", ua) else "desktop"


def referrer_site(ref: str | None, own_host: str) -> str | None:
    host = (urlsplit(ref).hostname or "").lower() if ref else ""
    host = host.removeprefix("www.")
    if not host or host in ("localhost", "127.0.0.1") or host == own_host.removeprefix("www."):
        return None
    return host[:120]


@router.post("/track", status_code=204)
def track(body: TrackIn, request: Request, db: Session = Depends(get_db),
          user: UserRecord | None = Depends(get_optional_user)):
    ua = request.headers.get("user-agent", "")
    path = body.path.split("?")[0].split("#")[0][:300]
    if not ua or BOTS.search(ua) or not path.startswith("/") or path.startswith(("/admin", "/api")):
        return Response(status_code=204)
    own_host = (request.headers.get("x-forwarded-host") or request.headers.get("host") or "").split(":")[0].lower()
    country = (request.headers.get("cf-ipcountry") or "").upper()
    utm = re.sub(r"[^\w.\-: ]", "", body.utm_source or "")[:80] or None  # "telegram:promo" = source:campaign
    db.add(PageView(visitor_id=body.visitor_id, user_id=uuid.UUID(user.id) if user else None, path=path,
                    referrer=referrer_site(body.referrer, own_host), utm_source=utm, device=device_of(ua),
                    country=country if re.fullmatch(r"[A-Z]{2}", country) and country not in ("XX", "T1") else None))
    if random.random() < 0.002:  # now and then, forget views older than KEEP_DAYS
        db.execute(delete(PageView).where(PageView.created_at < datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)))
    db.commit()
    return Response(status_code=204)


@router.get("/admin/stats")
def admin_stats(days: int = Query(30, ge=1, le=90), admin: UserRecord = Depends(require_admin),
                db: Session = Depends(get_db), users: CsvUserStore = Depends(get_user_store),
                settings: Settings = Depends(get_settings)):
    """Admin → Statistics: visits, sources, pages, sign-ups and tests (counts only, staff left out)."""
    return traffic.traffic(db, users.all(), settings, days)


@router.get("/admin/owner/overview")
def owner_overview(days: int = Query(30, ge=1, le=90), owner: UserRecord = Depends(require_owner),
                   db: Session = Depends(get_db), users: CsvUserStore = Depends(get_user_store),
                   settings: Settings = Depends(get_settings)):
    return stats.overview(db, users.all(), settings, days)


@router.get("/admin/owner/leaderboard")
def owner_leaderboard(period: str = Query("today", pattern="^(" + "|".join(leaderboard.PERIODS) + ")$"),
                      owner: UserRecord = Depends(require_owner), db: Session = Depends(get_db),
                      users: CsvUserStore = Depends(get_user_store), settings: Settings = Depends(get_settings)):
    return leaderboard.leaderboard(db, users.all(), settings, period, datetime.now(timezone.utc))


SHOWS = {
    "all": lambda r: True,
    "customers": lambda r: r["paid_orders"] > 0,
    "leads": lambda r: r["lead_score"] > 0,
    "checkout": lambda r: bool(r["unpaid_checkouts"]) and not r["paid_orders"],
    "new": lambda r: "New" in r["tags"],
    "active": lambda r: "Active" in r["tags"],
    "inactive": lambda r: "Inactive 30+ days" in r["tags"],
    "no_test": lambda r: r["tests_started"] == 0,
}
SORTS = {
    "last_active": lambda r: r["last_active"] or "",
    "lead": lambda r: r["lead_score"],
    "spent": lambda r: r["spent_paise"],
    "signed_up": lambda r: r["signed_up"] or "",
    "tests": lambda r: r["tests_finished"],
}


def _people(db, users, settings, q: str, show: str, sort: str) -> list[dict]:
    now = datetime.now(timezone.utc)
    rows = [p.out(now) for p in stats.people(db, users.all(), settings).values()]
    q = q.strip().lower()
    if q:
        digits = re.sub(r"\D", "", q)
        rows = [r for r in rows if q in r["name"].lower() or q in r["email"].lower()
                or (digits and digits in r["phone"])]
    rows = [r for r in rows if SHOWS[show](r)]
    return sorted(rows, key=SORTS[sort], reverse=True)


@router.get("/admin/owner/people")
def owner_people(q: str = Query("", max_length=100), show: str = Query("all", pattern="^(" + "|".join(SHOWS) + ")$"),
                 sort: str = Query("last_active", pattern="^(" + "|".join(SORTS) + ")$"),
                 owner: UserRecord = Depends(require_owner), db: Session = Depends(get_db),
                 users: CsvUserStore = Depends(get_user_store), settings: Settings = Depends(get_settings)):
    rows = _people(db, users, settings, q, show, sort)
    counts = {k: 0 for k in SHOWS}
    for r in _people(db, users, settings, "", "all", sort):
        for k, f in SHOWS.items():
            counts[k] += f(r)
    return {"items": rows[:500], "total": len(rows), "counts": counts}


def _cell(v) -> str:
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@") else s  # no spreadsheet formulas


@router.get("/admin/owner/people.csv")
def owner_people_csv(show: str = Query("all", pattern="^(" + "|".join(SHOWS) + ")$"),
                     owner: UserRecord = Depends(require_owner), db: Session = Depends(get_db),
                     users: CsvUserStore = Depends(get_user_store), settings: Settings = Depends(get_settings)):
    cols = ["name", "email", "phone", "primary_exam", "preparing", "signed_up", "last_active", "tests_finished", "best_pct",
            "paid_orders", "spent_paise", "packs", "unpaid_checkouts", "lead_score", "tags"]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(cols)
    for r in _people(db, users, settings, "", show, "lead"):
        w.writerow([_cell("; ".join(r[c]) if isinstance(r[c], list) else r[c]) for c in cols])
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"content-disposition": f'attachment; filename="students-{show}.csv"',
                             "cache-control": "no-store"})


@router.get("/admin/owner/people/{user_id}")
def owner_person(user_id: str, owner: UserRecord = Depends(require_owner), db: Session = Depends(get_db),
                 users: CsvUserStore = Depends(get_user_store), settings: Settings = Depends(get_settings)):
    user = users.get(user_id)
    if user is None:
        raise HTTPException(404, "No such student.")
    everyone = stats.people(db, users.all(), settings, include=user.id)
    now = datetime.now(timezone.utc)
    return {**stats.person_detail(db, user, everyone.get(user.id), now), "journey": journey.journey(db, user, now)}
