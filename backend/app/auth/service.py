"""Helpers shared by the auth, profile and admin routes."""
from fastapi import HTTPException, Response, status

from app.auth.csv_store import UserRecord
from app.auth.delivery import OtpDeliveryError, OtpSender
from app.auth.otp import OtpCooldownError, OtpError, OtpResult, OtpService
from app.auth.security import SESSION_COOKIE, SessionSigner
from app.auth.validation import mask_destination
from app.core.config import Settings
from app.schemas.auth import OtpRequestOut, UserOut


def to_out(user: UserRecord) -> UserOut:
    return UserOut(
        id=user.id, name=user.name, email=user.email, phone=user.phone, role=user.role,
        email_verified=bool(user.email_verified_at), phone_verified=bool(user.phone_verified_at),
        exam_codes=user.exam_code_list, primary_exam=user.primary_exam or None,
        home_path=user.home_path or None, home_label=user.home_label or None, created_at=user.created_at,
        preparing=user.preparing or None,
    )


def send_otp(
    *, purpose: str, user: UserRecord, channel: str, destination: str,
    otp: OtpService, sender: OtpSender, settings: Settings, payload: str = "",
) -> OtpRequestOut:
    if channel not in getattr(sender, "channels", {channel}):
        if purpose.startswith("verify_"):  # verifying a phone needs an SMS to that phone
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                                "Mobile number verification by SMS is not available yet.")
        channel, destination = "email", user.email  # e.g. login by mobile number: OTP goes to the email
    try:
        code = otp.issue(f"{purpose}:{user.id}", channel, rate_key=user.id, payload=payload)
    except OtpCooldownError as e:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, e.message,
                            headers={"Retry-After": str(e.retry_after)}) from None
    show = _may_show_code(user, settings)
    try:
        if not (show and settings.otp_delivery != "console"):  # a listed testing account is not emailed
            sender.send(channel, destination, code)
    except OtpDeliveryError as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(e)) from None
    masked = mask_destination(channel, destination)
    return OtpRequestOut(
        message=f"OTP sent to {masked}.",
        channel=channel,
        destination=masked,
        expires_in_seconds=otp.ttl,
        resend_after_seconds=otp.resend,
        can_correct_email=purpose == "login" and user.never_confirmed,
        dev_otp=code if show else None,
    )


def _may_show_code(user: UserRecord, settings: Settings) -> bool:
    """Development only: show the OTP on screen. With a list set, only to the listed testing accounts (whatever
    the delivery: they are not emailed); with no list, to everyone, and only with console delivery."""
    if not settings.is_development or settings.is_owner(user.email):
        return False  # the owner's code always goes to their inbox, never on screen
    allowed = {x.strip().lower() for x in settings.otp_show_code_only_for.split(",") if x.strip()}
    if not allowed:
        return settings.otp_delivery == "console"
    digits = lambda s: "".join(ch for ch in s if ch.isdigit())[-10:]
    return user.email.lower() in allowed or any(digits(user.phone) and digits(user.phone) == digits(a) for a in allowed)


def check_otp(*, purpose: str, user: UserRecord, code: str, otp: OtpService) -> OtpResult:
    try:
        return otp.verify(f"{purpose}:{user.id}", code)
    except OtpError as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, e.message) from None


def set_session_cookie(response: Response, user: UserRecord, settings: Settings, signer: SessionSigner,
                       via: str | None = None) -> None:
    response.set_cookie(
        SESSION_COOKIE, signer.dumps(user.id, user.session_version, via),
        max_age=settings.session_days * 86400, httponly=True, secure=settings.cookie_secure,
        samesite="lax", path="/",
    )
