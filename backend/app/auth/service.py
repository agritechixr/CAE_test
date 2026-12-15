"""Helpers shared by the auth, profile and admin routes."""
from fastapi import HTTPException, Response, status

from app.auth.csv_store import UserRecord
from app.auth.delivery import OtpSender
from app.auth.otp import OtpCooldownError, OtpError, OtpResult, OtpService
from app.auth.security import SESSION_COOKIE, SessionSigner
from app.auth.validation import mask_destination
from app.core.config import Settings
from app.schemas.auth import OtpRequestOut, UserOut


def to_out(user: UserRecord) -> UserOut:
    return UserOut(
        id=user.id, name=user.name, email=user.email, phone=user.phone, role=user.role,
        email_verified=bool(user.email_verified_at), phone_verified=bool(user.phone_verified_at),
        exam_codes=user.exam_code_list, primary_exam=user.primary_exam or None, created_at=user.created_at,
    )


def send_otp(
    *, purpose: str, user: UserRecord, channel: str, destination: str,
    otp: OtpService, sender: OtpSender, settings: Settings, payload: str = "",
) -> OtpRequestOut:
    try:
        code = otp.issue(f"{purpose}:{user.id}", channel, rate_key=user.id, payload=payload)
    except OtpCooldownError as e:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, e.message,
                            headers={"Retry-After": str(e.retry_after)}) from None
    sender.send(channel, destination, code)
    masked = mask_destination(channel, destination)
    return OtpRequestOut(
        message=f"OTP sent to {masked}.",
        channel=channel,
        destination=masked,
        expires_in_seconds=otp.ttl,
        resend_after_seconds=otp.resend,
        dev_otp=code if settings.is_development and settings.otp_delivery == "console" else None,
    )


def check_otp(*, purpose: str, user: UserRecord, code: str, otp: OtpService) -> OtpResult:
    try:
        return otp.verify(f"{purpose}:{user.id}", code)
    except OtpError as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, e.message) from None


def set_session_cookie(response: Response, user: UserRecord, settings: Settings, signer: SessionSigner) -> None:
    response.set_cookie(
        SESSION_COOKIE, signer.dumps(user.id, user.session_version),
        max_age=settings.session_days * 86400, httponly=True, secure=settings.cookie_secure,
        samesite="lax", path="/",
    )
