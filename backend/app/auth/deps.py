"""Shared auth objects, created once and overridable in tests."""
from functools import lru_cache

from fastapi import Cookie, Depends, HTTPException, status

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import CsvUserStore, UserRecord
from app.auth.delivery import OtpSender, build_sender
from app.auth.google import GoogleVerifier
from app.auth.otp import OtpService
from app.auth.security import SESSION_COOKIE, SessionSigner
from app.core.config import Settings, get_settings


@lru_cache
def get_user_store() -> CsvUserStore:
    return CsvUserStore(get_settings().users_csv_path)


@lru_cache
def get_audit_log() -> CsvAuditLog:
    return CsvAuditLog(get_settings().audit_csv_path)


@lru_cache
def get_otp_service() -> OtpService:
    s = get_settings()
    return OtpService(
        s.secret_key, s.otp_ttl_seconds, s.otp_resend_seconds, s.otp_max_attempts, s.otp_max_sends_per_window,
        state_path=s.otp_state_path,
    )


@lru_cache
def get_otp_sender() -> OtpSender:
    return build_sender(get_settings().otp_delivery, get_settings())


@lru_cache
def get_session_signer() -> SessionSigner:
    return SessionSigner(get_settings().secret_key)


def get_google_verifier(settings: Settings = Depends(get_settings)) -> GoogleVerifier | None:
    """None while GOOGLE_CLIENT_ID is not set: there is no Google button then."""
    client_id = settings.google_client_id.strip()
    return GoogleVerifier(client_id) if client_id else None


def get_current_user(
    session: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    settings: Settings = Depends(get_settings),
    signer: SessionSigner = Depends(get_session_signer),
    store: CsvUserStore = Depends(get_user_store),
) -> UserRecord:
    claims = signer.loads(session, settings.session_days * 86400) if session else None
    user = store.get(claims[0]) if claims else None
    # A changed session_version (password change, deactivation) invalidates older cookies.
    if user is None or not user.is_active or claims[1] != user.session_version:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Please log in.")
    return user


def opens_every_test(user: UserRecord) -> bool:
    """Admins and testers open every test without buying a pack (testers check tests as students see them)."""
    return user.role in ("admin", "tester")


def require_admin(user: UserRecord = Depends(get_current_user)) -> UserRecord:
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admins only.")
    return user


OWNER_ONLY = "Only the site owner can open this page."
OWNER_RELOGIN = "For your security, log out and log in again with your owner email and the code sent to it."


def require_owner(
    session: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    settings: Settings = Depends(get_settings),
    signer: SessionSigner = Depends(get_session_signer),
    user: UserRecord = Depends(require_admin),
) -> UserRecord:
    """The tracking pages: an admin whose email is in OWNER_EMAILS, logged in with that email's code recently."""
    if not settings.is_owner(user.email):
        raise HTTPException(status.HTTP_403_FORBIDDEN, OWNER_ONLY)
    claims = signer.claims(session, settings.owner_session_hours * 3600) if session else None
    if not claims or claims.get("via") != "email":
        raise HTTPException(status.HTTP_403_FORBIDDEN, OWNER_RELOGIN)
    return user


def get_optional_user(
    session: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    settings: Settings = Depends(get_settings),
    signer: SessionSigner = Depends(get_session_signer),
    store: CsvUserStore = Depends(get_user_store),
) -> UserRecord | None:
    """The logged-in user, or None for visitors (public pages that show more when logged in)."""
    try:
        return get_current_user(session, settings, signer, store)
    except HTTPException:
        return None
