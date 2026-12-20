"""Student reviews (shown only after an admin approves them) and phone/browser notification subscriptions."""
import uuid

from fastapi import APIRouter, Cookie, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import push
from app.auth.csv_store import CsvUserStore, UserRecord
from app.auth.deps import get_current_user, get_session_signer, get_user_store, require_admin
from app.auth.security import SESSION_COOKIE, SessionSigner
from app.core import clock
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.mocktests.analytics import short_name
from app.models import Attempt, PushSubscription, Review
from app.models.enums import AttemptStatus
from app.schemas.insights import (
    AdminReview, AdminReviewPage, MyReview, PublicReview, PushKey, PushStatus, PushSubscribeIn, PushUnsubscribeIn,
    ReviewDecision, ReviewIn,
)

router = APIRouter(tags=["reviews and notifications"])
REVIEW_STATUSES = ("pending", "approved", "rejected")


def optional_user(session: str | None = Cookie(default=None, alias=SESSION_COOKIE),
                  settings: Settings = Depends(get_settings), signer: SessionSigner = Depends(get_session_signer),
                  store: CsvUserStore = Depends(get_user_store)) -> UserRecord | None:
    try:
        return get_current_user(session, settings, signer, store)
    except HTTPException:
        return None


def _finished(db: Session, user_id) -> int:
    return db.scalar(select(func.count()).select_from(Attempt).where(
        Attempt.user_id == uuid.UUID(user_id), Attempt.status.in_([AttemptStatus.SUBMITTED, AttemptStatus.AUTO_SUBMITTED]))) or 0


# ---- reviews ----

@router.get("/reviews", response_model=list[PublicReview])
def approved_reviews(db: Session = Depends(get_db)):
    rows = db.scalars(select(Review).where(Review.status == "approved")
                      .order_by(Review.decided_at.desc().nulls_last(), Review.id.desc()).limit(12))
    return [PublicReview.model_validate(r, from_attributes=True) for r in rows]


@router.get("/me/review", response_model=MyReview)
def my_review(user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db)):
    taken = _finished(db, user.id)
    row = db.scalar(select(Review).where(Review.user_id == uuid.UUID(user.id)))
    return MyReview(can_review=taken > 0, tests_taken=taken,
                    review=AdminReview.model_validate(row, from_attributes=True) if row else None)


@router.put("/me/review", response_model=MyReview)
def write_review(body: ReviewIn, user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db)):
    taken = _finished(db, user.id)
    if not taken:
        raise HTTPException(403, "Finish at least one test before writing a review.")
    exam = body.exam_code if body.exam_code in user.exam_code_list else (user.exam_code_list or [None])[0]
    row = db.scalar(select(Review).where(Review.user_id == uuid.UUID(user.id)))
    if row is None:
        row = Review(user_id=uuid.UUID(user.id))
        db.add(row)
    row.name, row.exam_code, row.rating, row.text, row.tests_taken = (
        short_name(user.name), exam, body.rating, body.text, taken)
    row.status, row.decided_at, row.decided_by = "pending", None, None  # every change is checked again
    db.commit()
    return MyReview(can_review=True, tests_taken=taken, review=AdminReview.model_validate(row, from_attributes=True))


@router.get("/admin/reviews", response_model=AdminReviewPage)
def list_reviews(status: str = "pending", admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    if status not in REVIEW_STATUSES:
        raise HTTPException(422, "Unknown status.")
    rows = db.scalars(select(Review).where(Review.status == status).order_by(Review.updated_at.desc()).limit(200))
    counts = dict(db.execute(select(Review.status, func.count()).group_by(Review.status)).all())
    return AdminReviewPage(items=[AdminReview.model_validate(r, from_attributes=True) for r in rows],
                           counts={s: counts.get(s, 0) for s in REVIEW_STATUSES})


@router.patch("/admin/reviews/{review_id}", response_model=AdminReview)
def decide_review(review_id: int, body: ReviewDecision, admin: UserRecord = Depends(require_admin),
                  db: Session = Depends(get_db)):
    row = db.get(Review, review_id)
    if row is None:
        raise HTTPException(404, "Review not found.")
    row.status, row.decided_at, row.decided_by = body.status, clock.now(), uuid.UUID(admin.id)
    db.commit()
    return AdminReview.model_validate(row, from_attributes=True)


# ---- notifications ----

@router.get("/push/key", response_model=PushKey)
def push_key(settings: Settings = Depends(get_settings)):
    return PushKey(key=push.public_key(settings))


@router.post("/push/subscribe", response_model=PushStatus)
def subscribe(body: PushSubscribeIn, user: UserRecord | None = Depends(optional_user), db: Session = Depends(get_db)):
    row = db.scalar(select(PushSubscription).where(PushSubscription.endpoint == body.endpoint))
    if row is None:
        row = PushSubscription(endpoint=body.endpoint)
        db.add(row)
    row.p256dh, row.auth, row.failures = body.keys.p256dh, body.keys.auth, 0
    if user is not None:  # a logged-in student hears only about their own exams' new tests
        row.user_id, row.exam_codes = uuid.UUID(user.id), user.exam_code_list or None
    db.commit()
    return PushStatus(subscribed=True)


@router.post("/push/unsubscribe", response_model=PushStatus)
def unsubscribe(body: PushUnsubscribeIn, db: Session = Depends(get_db)):
    row = db.scalar(select(PushSubscription).where(PushSubscription.endpoint == body.endpoint))
    if row is not None:
        db.delete(row)
        db.commit()
    return PushStatus(subscribed=False)
