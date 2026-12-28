"""Signup, OTP login, forgot/reset password and logout."""
from dataclasses import replace

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import CsvUserStore, DuplicateUserError, UserRecord, now_iso
from app.auth.delivery import OtpSender
from app.auth.deps import get_audit_log, get_otp_sender, get_otp_service, get_session_signer, get_user_store
from app.auth.otp import OtpRateLimitError, OtpService
from app.auth.security import SESSION_COOKIE, SessionSigner, hash_password, verify_password
from app.auth.service import check_otp, send_otp, set_session_cookie, to_out
from app.auth.validation import parse_identifier
from app.commerce import early
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.schemas.auth import (
    EmailCorrectIn,
    OtpRequestIn,
    OtpRequestOut,
    OtpVerifyIn,
    PasswordResetIn,
    SignupIn,
    SignupOut,
    UserOut,
)

router = APIRouter(prefix="/auth", tags=["auth"])

EMAIL_CORRECT_TRIES = 5  # per account in 15 minutes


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


@router.post("/email/correct", response_model=OtpRequestOut)
def correct_signup_email(
    body: EmailCorrectIn,
    store: CsvUserStore = Depends(get_user_store),
    otp: OtpService = Depends(get_otp_service),
    sender: OtpSender = Depends(get_otp_sender),
    settings: Settings = Depends(get_settings),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    """A student who mistyped the email at sign-up never gets the code, and cannot sign up again with the same
    mobile number. With the password they chose they put the address right and get a new code there.
    Only for an account nobody has ever logged in to; everyone else changes the email in the profile."""
    _, user = find_by_identifier(body.identifier, store)
    confirmed = HTTPException(status.HTTP_409_CONFLICT,
                              "This account is already confirmed. Log in, then change the email in your profile.")
    if not user.never_confirmed or user.role != "student":
        raise confirmed
    try:
        otp.count_try(f"email_correct:{user.id}", EMAIL_CORRECT_TRIES)
    except OtpRateLimitError as e:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many tries. Please wait 15 minutes and try again.",
                            headers={"Retry-After": str(e.retry_after)}) from None
    if not verify_password(user.password_hash, body.password):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "The password is not correct. Use the one you chose at sign-up.")
    if body.new_email == user.email:
        raise HTTPException(status.HTTP_409_CONFLICT, "That is the same email address. Please type the correct one.")
    if store.find(email=body.new_email) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Another account already uses this email address.")
    # The new code replaces the one sent to the wrong address, which stops working. The email is changed only
    # after the code is on its way, so a failed send leaves the account as it was.
    key = f"login:{user.id}"
    otp.allow_resend(key)
    otp.cancel(f"reset:{user.id}")
    sent = send_otp(purpose="login", user=replace(user, email=body.new_email), channel="email",
                    destination=body.new_email, otp=otp, sender=sender, settings=settings)
    try:
        changed = store.correct_email(user.id, body.new_email)
    except DuplicateUserError:
        otp.cancel(key)
        raise HTTPException(status.HTTP_409_CONFLICT, "Another account already uses this email address.") from None
    if changed is None:
        otp.cancel(key)
        raise confirmed
    audit.record(user.id, "email.correct", user.id, {"from": user.email, "to": body.new_email})
    return sent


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
