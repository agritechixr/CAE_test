"""Signup, OTP login, forgot/reset password and logout."""
import secrets
from dataclasses import replace

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import CsvUserStore, DuplicateUserError, UserRecord, now_iso
from app.auth.delivery import OtpSender
from app.auth.deps import get_audit_log, get_google_verifier, get_otp_sender, get_otp_service, get_session_signer, get_user_store
from app.auth.google import GoogleError, GoogleUnavailable, GoogleVerifier
from app.auth.otp import OtpRateLimitError, OtpService
from app.auth.security import SESSION_COOKIE, SessionSigner, hash_password, verify_password
from app.auth.service import check_otp, send_otp, set_session_cookie, to_out
from app.auth.validation import normalize_name, parse_identifier
from app.commerce import early
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.schemas.auth import (
    EmailCorrectIn,
    GoogleLoginIn,
    GoogleLoginOut,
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
            name=body.name, email=body.email, phone=body.phone, password_hash=hash_password(body.password),
            preparing=body.preparing or "",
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
    # Receiving the OTP proves the user controls that email or phone.
    # "email" only when the code went to the email address typed in: the owner pages need that.
    return finish_login(user, proved=result.channel, via="email" if kind == "email" else "phone",
                        response=response, store=store, signer=signer, settings=settings, audit=audit, db=db)


def finish_login(user: UserRecord, *, proved: str, via: str, response: Response, store: CsvUserStore,
                 signer: SessionSigner, settings: Settings, audit: CsvAuditLog, db: Session) -> UserOut:
    """After a code or Google proved the email (or phone): note the login, set the cookie, give a free place."""
    now = now_iso()
    changes: dict[str, str] = {"last_login_at": now}
    if not getattr(user, f"{proved}_verified_at"):
        changes[f"{proved}_verified_at"] = now
    user = store.update(user.id, **changes)
    set_session_cookie(response, user, settings, signer, via=via)
    if settings.is_owner(user.email):
        audit.record(user.id, "owner.login", user.id, {"via": via})
    try:  # free for the first students; a problem here must not stop the login
        given = early.give(db, user, settings.early_free_students)
        if given:
            db.commit()
            audit.record(user.id, "early.free", user.id, {"packs": given})
    except Exception:  # noqa: BLE001
        db.rollback()
    return to_out(user)


@router.get("/google")
def google_settings(settings: Settings = Depends(get_settings)):
    """The public client ID for the Google button; blank when it is not set up."""
    return {"client_id": settings.google_client_id.strip()}


@router.post("/google", response_model=GoogleLoginOut)
def google_login(
    body: GoogleLoginIn,
    response: Response,
    store: CsvUserStore = Depends(get_user_store),
    google: GoogleVerifier | None = Depends(get_google_verifier),
    signer: SessionSigner = Depends(get_session_signer),
    settings: Settings = Depends(get_settings),
    audit: CsvAuditLog = Depends(get_audit_log),
    db: Session = Depends(get_db),
):
    """Log in with Google, or sign up: a new student gives the mobile number once, and never types an email or code.
    The owner pages still ask for the email code (the login is marked "google")."""
    if google is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Google login is not available. Please use the email code.")
    try:
        person = google.verify(body.credential)
    except GoogleError as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(e)) from None
    except GoogleUnavailable:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            "Google login is not answering. Please try again, or use the email code.") from None
    user = store.find(email=person.email)
    if user is None:
        if not body.phone:
            return GoogleLoginOut(needs_phone=True, name=person.name, email=person.email)
        try:
            name = normalize_name(person.name)
        except ValueError:  # an empty or odd Google name: the student can change it in the profile
            name = "Student"
        try:  # a random password: "Forgot password" sets a real one if it is ever needed
            user = store.create(name=name, email=person.email, phone=body.phone,
                                password_hash=hash_password(secrets.token_urlsafe(32)), preparing=body.preparing or "")
        except DuplicateUserError as e:
            label = "email address" if e.field == "email" else "mobile number"
            raise HTTPException(status.HTTP_409_CONFLICT, f"An account with this {label} already exists.") from None
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account is disabled. Please contact support.")
    out = finish_login(user, proved="email", via="google", response=response, store=store, signer=signer,
                       settings=settings, audit=audit, db=db)
    return GoogleLoginOut(user=out, name=out.name, email=out.email)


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
