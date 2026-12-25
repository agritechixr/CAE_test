"""The logged-in student's own profile, contacts, password and exam selection."""
from datetime import datetime, timezone

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import CsvUserStore, DuplicateUserError, UserRecord, now_iso
from app.auth.delivery import OtpSender
from app.auth.deps import (
    get_audit_log,
    get_current_user,
    get_otp_sender,
    get_otp_service,
    get_session_signer,
    get_user_store,
)
from app.auth.otp import OtpService
from app.auth.security import SESSION_COOKIE, SessionSigner, hash_password, verify_password
from app.auth.service import check_otp, send_otp, set_session_cookie, to_out
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.models import Examination
from app.schemas.auth import (
    HomePaperIn,
    ContactChangeRequestIn,
    ContactOtpIn,
    ExamSelectionIn,
    MyExamsOut,
    OtpRequestOut,
    PasswordChangeIn,
    ProfileUpdateIn,
    SelectedExamOut,
    UserOut,
    VerifyRequestIn,
)

router = APIRouter(prefix="/me", tags=["student profile"])


def _require_password(user: UserRecord, password: str) -> None:
    if not verify_password(user.password_hash, password):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Current password is incorrect.")


RENEW_AFTER_SECONDS = 86400


@router.get("", response_model=UserOut)
def me(
    response: Response,
    session: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    user: UserRecord = Depends(get_current_user),
    signer: SessionSigner = Depends(get_session_signer),
    settings: Settings = Depends(get_settings),
):
    """The logged-in user. A login older than a day is renewed, so regular visitors stay logged in.

    The renewed cookie does not carry `via`: the owner's tracking pages still need a fresh login by email code.
    """
    claims = signer.claims(session, settings.session_days * 86400) if session else None
    if claims and (datetime.now(timezone.utc) - claims["issued"]).total_seconds() > RENEW_AFTER_SECONDS:
        set_session_cookie(response, user, settings, signer)
    return to_out(user)


@router.patch("", response_model=UserOut)
def update_profile(
    body: ProfileUpdateIn,
    user: UserRecord = Depends(get_current_user),
    store: CsvUserStore = Depends(get_user_store),
):
    return to_out(store.update(user.id, name=body.name))


@router.put("/home", response_model=UserOut)
def set_home_paper(
    body: HomePaperIn,
    user: UserRecord = Depends(get_current_user),
    store: CsvUserStore = Depends(get_user_store),
):
    """Keep a paper page as the student's own ("Your paper"), on every device they log in from."""
    return to_out(store.update(user.id, home_path=body.path, home_label=body.label))


@router.delete("/home", response_model=UserOut)
def clear_home_paper(user: UserRecord = Depends(get_current_user), store: CsvUserStore = Depends(get_user_store)):
    return to_out(store.update(user.id, home_path="", home_label=""))


@router.post("/password", response_model=UserOut)
def change_password(
    body: PasswordChangeIn,
    response: Response,
    user: UserRecord = Depends(get_current_user),
    store: CsvUserStore = Depends(get_user_store),
    signer: SessionSigner = Depends(get_session_signer),
    settings: Settings = Depends(get_settings),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    _require_password(user, body.current_password)
    user = store.update(user.id, password_hash=hash_password(body.new_password),
                        session_version=user.session_version + 1)
    audit.record(user.id, "password.change", user.id)
    # Other devices are logged out; this one gets a fresh cookie.
    set_session_cookie(response, user, settings, signer)
    return to_out(user)


# --- verify the current email / phone ---

@router.post("/verify/request", response_model=OtpRequestOut)
def request_verification(
    body: VerifyRequestIn,
    user: UserRecord = Depends(get_current_user),
    otp: OtpService = Depends(get_otp_service),
    sender: OtpSender = Depends(get_otp_sender),
    settings: Settings = Depends(get_settings),
):
    if getattr(user, f"{body.kind}_verified_at"):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Your {body.kind} is already verified.")
    return send_otp(purpose=f"verify_{body.kind}", user=user, channel=body.kind,
                    destination=getattr(user, body.kind), otp=otp, sender=sender, settings=settings)


@router.post("/verify/confirm", response_model=UserOut)
def confirm_verification(
    body: ContactOtpIn,
    user: UserRecord = Depends(get_current_user),
    store: CsvUserStore = Depends(get_user_store),
    otp: OtpService = Depends(get_otp_service),
):
    check_otp(purpose=f"verify_{body.kind}", user=user, code=body.otp, otp=otp)
    return to_out(store.update(user.id, **{f"{body.kind}_verified_at": now_iso()}))


# --- change email / phone: password first, then OTP to the NEW address ---

@router.post("/contact/request", response_model=OtpRequestOut)
def request_contact_change(
    body: ContactChangeRequestIn,
    user: UserRecord = Depends(get_current_user),
    store: CsvUserStore = Depends(get_user_store),
    otp: OtpService = Depends(get_otp_service),
    sender: OtpSender = Depends(get_otp_sender),
    settings: Settings = Depends(get_settings),
):
    _require_password(user, body.current_password)
    if getattr(user, body.kind) == body.value:
        raise HTTPException(status.HTTP_409_CONFLICT, f"That is already your {body.kind}.")
    existing = store.find(email=body.value) if body.kind == "email" else store.find(phone=body.value)
    if existing is not None:
        label = "email address" if body.kind == "email" else "mobile number"
        raise HTTPException(status.HTTP_409_CONFLICT, f"Another account already uses this {label}.")
    return send_otp(purpose=f"change_{body.kind}", user=user, channel=body.kind, destination=body.value,
                    otp=otp, sender=sender, settings=settings, payload=body.value)


@router.post("/contact/confirm", response_model=UserOut)
def confirm_contact_change(
    body: ContactOtpIn,
    user: UserRecord = Depends(get_current_user),
    store: CsvUserStore = Depends(get_user_store),
    otp: OtpService = Depends(get_otp_service),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    result = check_otp(purpose=f"change_{body.kind}", user=user, code=body.otp, otp=otp)
    old = getattr(user, body.kind)
    try:
        user = store.change_contact(user.id, body.kind, result.payload, now_iso())
    except DuplicateUserError:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Another account already uses this {body.kind}.") from None
    audit.record(user.id, f"{body.kind}.change", user.id, {"from": old, "to": result.payload})
    return to_out(user)


# --- examinations the student prepares for ---

def _my_exams(user: UserRecord, db: Session) -> MyExamsOut:
    codes = user.exam_code_list
    found = {
        e.code: e
        for e in db.scalars(
            select(Examination).where(Examination.code.in_(codes), Examination.is_active)
            .options(selectinload(Examination.category))
        )
    } if codes else {}
    exams = [
        SelectedExamOut(code=c, name=found[c].name, short_name=found[c].short_name,
                        category=found[c].category.name if found[c].category else None)
        for c in codes if c in found
    ]
    primary = user.primary_exam if user.primary_exam in found else (exams[0].code if exams else None)
    return MyExamsOut(primary_exam=primary, examinations=exams)


@router.get("/exams", response_model=MyExamsOut)
def my_exams(user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db)):
    return _my_exams(user, db)


@router.put("/exams", response_model=MyExamsOut)
def select_exams(
    body: ExamSelectionIn,
    user: UserRecord = Depends(get_current_user),
    store: CsvUserStore = Depends(get_user_store),
    db: Session = Depends(get_db),
):
    if body.exam_codes:
        active = set(db.scalars(
            select(Examination.code).where(Examination.code.in_(body.exam_codes), Examination.is_active)
        ))
        unknown = [c for c in body.exam_codes if c not in active]
        if unknown:
            raise HTTPException(422, f"Unknown examination: {', '.join(unknown)}")
    user = store.update(user.id, exam_codes=";".join(body.exam_codes), primary_exam=body.primary_exam or "")
    return _my_exams(user, db)
