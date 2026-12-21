"""Turning the weekly student email off (and on again) from the link in the email: no login, a signed link."""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.csv_store import CsvUserStore
from app.auth.deps import get_user_store
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.models import EmailPref
from app.weekly import token_ok

router = APIRouter(tags=["email"])


class WeeklyState(BaseModel):
    weekly: bool
    first_name: str


def _check(settings: Settings, u: str, t: str) -> uuid.UUID:
    try:
        user_id = uuid.UUID(u)
    except ValueError:
        raise HTTPException(404, detail="This link is not valid.") from None
    if not token_ok(settings, str(user_id), t):
        raise HTTPException(404, detail="This link is not valid.")
    return user_id


def _state(db: Session, users: CsvUserStore, user_id: uuid.UUID) -> WeeklyState:
    pref = db.get(EmailPref, user_id)
    user = users.get(str(user_id))
    first = ((user.name if user else "") or "").strip().split(" ")[0]
    return WeeklyState(weekly=pref is None or pref.weekly, first_name=first)


def _set(db: Session, user_id: uuid.UUID, on: bool) -> None:
    pref = db.get(EmailPref, user_id) or EmailPref(user_id=user_id)
    pref.weekly = on
    db.add(pref)
    db.commit()


@router.get("/email/weekly", response_model=WeeklyState)
def weekly_state(u: str = Query(..., max_length=40), t: str = Query(..., max_length=64),
                 db: Session = Depends(get_db), settings: Settings = Depends(get_settings),
                 users: CsvUserStore = Depends(get_user_store)):
    return _state(db, users, _check(settings, u, t))


@router.post("/email/unsubscribe", response_model=WeeklyState)
def unsubscribe(u: str = Query(..., max_length=40), t: str = Query(..., max_length=64),
                db: Session = Depends(get_db), settings: Settings = Depends(get_settings),
                users: CsvUserStore = Depends(get_user_store)):
    """Also the mail app's one-click unsubscribe (List-Unsubscribe-Post)."""
    user_id = _check(settings, u, t)
    _set(db, user_id, False)
    return _state(db, users, user_id)


@router.post("/email/subscribe", response_model=WeeklyState)
def subscribe(u: str = Query(..., max_length=40), t: str = Query(..., max_length=64),
              db: Session = Depends(get_db), settings: Settings = Depends(get_settings),
              users: CsvUserStore = Depends(get_user_store)):
    user_id = _check(settings, u, t)
    _set(db, user_id, True)
    return _state(db, users, user_id)
