"""Signup, OTP login, forgot/reset password and logout."""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import CsvUserStore, DuplicateUserError, UserRecord, now_iso
from app.auth.delivery import OtpSender
from app.auth.deps import get_audit_log, get_otp_sender, get_otp_service, get_session_signer, get_user_store
from app.auth.otp import OtpService
from app.auth.security import SESSION_COOKIE, SessionSigner, hash_password
from app.auth.service import check_otp, send_otp, set_session_cookie, to_out
from app.auth.validation import parse_identifier
from app.commerce import early
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.schemas.auth import (
    OtpRequestIn,
    OtpRequestOut,
    OtpVerifyIn,
    PasswordResetIn,
    SignupIn,
    SignupOut,
    UserOut,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def find_by_identifier(identifier: str, store: CsvUserStore) -> tuple[str, UserRecord]:
    try:
        kind, value = parse_identifier(identifier)
    except ValueError as e:
        raise HTTPException(422, str(e)) from None
    user = store.find(email=value) if kind == "email" else store.find(phone=value)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No account found. Please sign up first.")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account is disabled. Please contact support.")
    return kind, user


@router.post("/signup", response_model=SignupOut, status_code=status.HTTP_201_CREATED)
def signup(body: SignupIn, store: CsvUserStore = Depends(get_user_store)):
    try:
        user = store.create(
            name=body.name, email=body.email, phone=body.phone, password_hash=hash_password(body.password)
        )
    except DuplicateUserError as e:
        label = "email address" if e.field == "email" else "mobile number"
        raise HTTPException(status.HTTP_409_CONFLICT, f"An account with this {label} already exists.") from None
    return SignupOut(user=to_out(user), message="Account created. Verify the OTP to log in.")


@router.post("/otp/request", response_model=OtpRequestOut)
def request_login_otp(
    body: OtpRequestIn,
    store: CsvUserStore = Depends(get_user_store),
    otp: OtpService = Depends(get_otp_service),
    sender: OtpSender = Depends(get_otp_sender),
    settings: Settings = Depends(get_settings),
):
    kind, user = find_by_identifier(body.identifier, store)
    return send_otp(purpose="login", user=user, channel=kind, destination=getattr(user, kind),
                    otp=otp, sender=sender, settings=settings)


@router.post("/otp/verify", response_model=UserOut)
def verify_login_otp(
    body: OtpVerifyIn,
    response: Response,
    store: CsvUserStore = Depends(get_user_store),
    otp: OtpService = Depends(get_otp_service),
    signer: SessionSigner = Depends(get_session_signer),
    settings: Settings = Depends(get_settings),
    audit: CsvAuditLog = Depends(get_audit_log),
    db: Session = Depends(get_db),
):
    kind, user = find_by_identifier(body.identifier, store)
    result = check_otp(purpose="login", user=user, code=body.otp, otp=otp)
    now = now_iso()
    changes: dict[str, str] = {"last_login_at": now}
    # Receiving the OTP proves the user controls that email or phone.
    if not getattr(user, f"{result.channel}_verified_at"):
        changes[f"{result.channel}_verified_at"] = now
    user = store.update(user.id, **changes)
    # "email" only when the code went to the email address typed in: the owner pages need that.
    set_session_cookie(response, user, settings, signer, via="email" if kind == "email" else "phone")
    if settings.is_owner(user.email):
        audit.record(user.id, "owner.login", user.id, {"via": kind})
    try:  # free for the first students; a problem here must not stop the login
        given = early.give(db, user, settings.early_free_students)
        if given:
            db.commit()
            audit.record(user.id, "early.free", user.id, {"packs": given})
    except Exception:  # noqa: BLE001
        db.rollback()
    return to_out(user)


@router.post("/password/forgot", response_model=OtpRequestOut)
def forgot_password(
    body: OtpRequestIn,
    store: CsvUserStore = Depends(get_user_store),
    otp: OtpService = Depends(get_otp_service),
    sender: OtpSender = Depends(get_otp_sender),
    settings: Settings = Depends(get_settings),
):
    kind, user = find_by_identifier(body.identifier, store)
    return send_otp(purpose="reset", user=user, channel=kind, destination=getattr(user, kind),
                    otp=otp, sender=sender, settings=settings)


@router.post("/password/reset")
def reset_password(
    body: PasswordResetIn,
    store: CsvUserStore = Depends(get_user_store),
    otp: OtpService = Depends(get_otp_service),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    kind, user = find_by_identifier(body.identifier, store)
    result = check_otp(purpose="reset", user=user, code=body.otp, otp=otp)
    changes: dict[str, object] = {
        "password_hash": hash_password(body.new_password),
        "session_version": user.session_version + 1,  # log out everywhere
    }
    if not getattr(user, f"{result.channel}_verified_at"):
        changes[f"{result.channel}_verified_at"] = now_iso()
    store.update(user.id, **changes)
    audit.record(user.id, "password.reset", user.id, {"via": kind})
    return {"message": "Password updated. Please log in again."}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, settings: Settings = Depends(get_settings)):
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, secure=settings.cookie_secure, samesite="lax")
