"""Signup with name/email/phone/password; login with email or phone + OTP."""
from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.auth.csv_store import CsvUserStore, DuplicateUserError, UserRecord, now_iso
from app.auth.delivery import OtpSender
from app.auth.deps import get_current_user, get_otp_sender, get_otp_service, get_session_signer, get_user_store
from app.auth.otp import OtpCooldownError, OtpError, OtpService
from app.auth.security import SESSION_COOKIE, SessionSigner, hash_password
from app.auth.validation import mask_destination, parse_identifier
from app.core.config import Settings, get_settings
from app.schemas.auth import OtpRequestIn, OtpRequestOut, OtpVerifyIn, SignupIn, SignupOut, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


def to_out(user: UserRecord) -> UserOut:
    return UserOut(
        id=user.id, name=user.name, email=user.email, phone=user.phone, role=user.role,
        email_verified=bool(user.email_verified_at), phone_verified=bool(user.phone_verified_at),
    )


def _find_by_identifier(identifier: str, store: CsvUserStore) -> tuple[str, UserRecord]:
    try:
        kind, value = parse_identifier(identifier)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e)) from None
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
def request_otp(
    body: OtpRequestIn,
    store: CsvUserStore = Depends(get_user_store),
    otp: OtpService = Depends(get_otp_service),
    sender: OtpSender = Depends(get_otp_sender),
    settings: Settings = Depends(get_settings),
):
    kind, user = _find_by_identifier(body.identifier, store)
    try:
        code = otp.issue(user.id, kind)
    except OtpCooldownError as e:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, e.message,
                            headers={"Retry-After": str(e.retry_after)}) from None
    destination = user.email if kind == "email" else user.phone
    sender.send(kind, destination, code)
    masked = mask_destination(kind, destination)
    return OtpRequestOut(
        message=f"OTP sent to {masked}.",
        channel=kind,
        destination=masked,
        expires_in_seconds=otp.ttl,
        resend_after_seconds=otp.resend,
        dev_otp=code if settings.is_development and settings.otp_delivery == "console" else None,
    )


@router.post("/otp/verify", response_model=UserOut)
def verify_otp(
    body: OtpVerifyIn,
    response: Response,
    store: CsvUserStore = Depends(get_user_store),
    otp: OtpService = Depends(get_otp_service),
    signer: SessionSigner = Depends(get_session_signer),
    settings: Settings = Depends(get_settings),
):
    _, user = _find_by_identifier(body.identifier, store)
    try:
        channel = otp.verify(user.id, body.otp)
    except OtpError as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, e.message) from None

    now = now_iso()
    changes: dict[str, str] = {"last_login_at": now}
    # Receiving the OTP proves the user controls that email or phone.
    if channel == "email" and not user.email_verified_at:
        changes["email_verified_at"] = now
    if channel == "phone" and not user.phone_verified_at:
        changes["phone_verified_at"] = now
    user = store.update(user.id, **changes)

    response.set_cookie(
        SESSION_COOKIE, signer.dumps(user.id),
        max_age=settings.session_days * 86400, httponly=True, secure=settings.cookie_secure,
        samesite="lax", path="/",
    )
    return to_out(user)


@router.get("/me", response_model=UserOut)
def me(user: UserRecord = Depends(get_current_user)):
    return to_out(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, settings: Settings = Depends(get_settings)):
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, secure=settings.cookie_secure, samesite="lax")
