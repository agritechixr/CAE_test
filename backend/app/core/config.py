from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


DEV_SECRET_KEY = "dev-only-insecure-secret-key-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Agricultural Engineering Mock Test Platform"
    environment: str = "development"
    database_url: str = "postgresql+psycopg://agri:agri@localhost:5432/agri"
    # Connections per worker process: keep workers x (pool + overflow) under Postgres max_connections (100).
    db_pool_size: int = 10
    db_max_overflow: int = 10
    rate_limits: bool = True  # per-IP limits on login, payments and test starts
    # Comma-separated list of allowed browser origins.
    cors_origins: str = "http://localhost:3000"
    site_url: str = "https://agriengg-tests.in"  # the public website, for links in emails

    # --- Authentication ---
    # Signs login cookies and OTP hashes. MUST be set to a long random value in production.
    secret_key: str = DEV_SECRET_KEY
    users_csv_path: str = "data/users.csv"
    audit_csv_path: str = "data/audit_log.csv"
    media_dir: str = "data/media"  # uploaded question images
    # Private documents (previous-year papers, notes). Never inside the git repo's tracked files.
    documents_dir: str = "data/documents"
    # Where NEW documents are stored: "local" (documents_dir) or "gdrive" (a Google Drive folder).
    documents_storage: str = "local"
    gdrive_folder_id: str = ""  # keep it in .env, not in the public repo
    gdrive_token_file: str = "data/gdrive_token.json"  # written by `python -m app.gdrive_auth`
    session_days: int = 30  # a login lasts this long after the last visit (renewed by GET /me once a day)
    otp_ttl_seconds: int = 300  # an OTP is valid for 5 minutes
    otp_resend_seconds: int = 60  # wait before another OTP can be requested
    otp_max_attempts: int = 5  # wrong entries before the OTP is cancelled
    otp_max_sends_per_window: int = 5  # OTPs per account per 15 minutes
    # Pending OTPs, shared by all API worker processes (hashes only, never the codes).
    otp_state_path: str = "data/otp_state.json"
    # "console" prints OTPs to the server log (development only); "email" sends them over SMTP.
    otp_delivery: str = "console"
    # Development only: with OTP_DELIVERY=console the login page shows the code. When the development site is
    # opened to testers over the internet, list the testing accounts here (emails or mobile numbers, comma
    # separated): only they see their code on screen; every other account (admins included) cannot log in
    # from outside, as its code goes to the server log only.
    otp_show_code_only_for: str = ""
    smtp_host: str = ""
    smtp_port: int = 587  # 587 = STARTTLS; 465 with SMTP_SSL=true
    smtp_ssl: bool = False
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""  # e.g. "AgriEngg Mock Tests <no-reply@yourdomain.in>"
    # OTP_DELIVERY=gmail: send through the Gmail API as one Gmail account ("Sign in with Google", no password
    # stored). Connect it once with `python -m app.gmail_auth <client_secret.json> "Name <address@gmail.com>"`.
    gmail_token_file: str = "data/gmail_token.json"
    gmail_from: str = ""

    # "Continue with Google" on the login and sign-up pages: the public client ID of a Google "Web application" client
    # (…apps.googleusercontent.com). Blank = no button. No client secret is needed.
    google_client_id: str = ""

    # --- Payments (Week 7) ---
    # "razorpay" for real payments; "fake" (development only) simulates a successful payment; "upi": students pay
    # the owner's UPI ID by hand (QR on the pack page), then send the UPI reference number, and the owner gives
    # access in Admin > Sales after checking the bank app.
    payments_provider: str = "fake"
    # UPI mode only (set in backend/.env, never in the repo): the UPI ID and the payee name shown with the QR.
    upi_id: str = ""
    upi_name: str = ""
    razorpay_key_id: str = ""  # public key id (rzp_test_... / rzp_live_...)
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""
    business_name: str = "AgriEngg Mock Tests"
    # Where contact-form messages are emailed (blank = SMTP_USERNAME). Needs SMTP settings; without them
    # messages are only saved and shown under Admin > Messages.
    contact_inbox: str = ""
    # The site owner's email(s), comma-separated (set in backend/.env, never in the repo). Only they open the
    # Admin > Overview and People pages, and only after logging in with that email and the code sent to it,
    # within the last OWNER_SESSION_HOURS hours.
    owner_emails: str = ""
    # The coupon shown as the launch offer on the home page and applied by itself on the pack pages (while it is
    # active and has uses left). Create or change it in Admin > Sales > Coupons.
    launch_offer_code: str = "LAUNCH50"
    # The first this many students get every paid pack free, for its normal validity (app/commerce/early.py).
    # 0 ends the offer for new students (those with a place keep it).
    early_free_students: int = 100
    # Phone/browser notifications (web push): the private VAPID key file, made by `python -m app.push.keys`
    # (kept in data/, never in the repo). No file = notifications are off.
    vapid_private_key_file: str = "data/vapid_private.pem"
    owner_session_hours: int = 12
    # Telegram: the site's bot posts the daily quiz, approved notices and newly opened full mocks to these chats
    # (set in backend/.env, never in the repo; see app/telegram.py). Blank token: Telegram is off.
    telegram_bot_token: str = ""
    telegram_chats: str = ""
    # Groups to post to as well (usernames or ids, comma-separated): they get the posts once their admins have added
    # the bot; until then they are skipped. No pinned list there.
    telegram_groups: str = ""
    # Post the daily free-test poster (app/promo.py) with the daily run.
    telegram_promo: bool = False
    # The site's WhatsApp channel (https://whatsapp.com/channel/...), named at the end of every Telegram post. Blank: left out.
    whatsapp_channel: str = ""
    instagram_page: str = ""  # the same, for Instagram
    linkedin_page: str = ""  # the same, for the LinkedIn page (its public address, not the /admin/ one)

    def is_owner(self, email: str) -> bool:
        owners = {e.strip().lower() for e in self.owner_emails.split(",") if e.strip()}
        return bool(email) and email.strip().lower() in owners

    @property
    def is_development(self) -> bool:
        return self.environment == "development"

    @property
    def cookie_secure(self) -> bool:
        return not self.is_development

    def check_production_safety(self) -> None:
        if self.is_development:
            return
        if self.secret_key == DEV_SECRET_KEY or len(self.secret_key) < 32:
            raise RuntimeError("Set SECRET_KEY to a random value of at least 32 characters.")
        if self.otp_delivery == "console":
            raise RuntimeError("OTP_DELIVERY=console is for development only; configure an SMS/email provider.")
        if self.otp_delivery == "email" and not (self.smtp_host and self.smtp_from):
            raise RuntimeError("OTP_DELIVERY=email needs SMTP_HOST and SMTP_FROM.")
        if self.otp_delivery == "gmail" and not self.gmail_from:
            raise RuntimeError("OTP_DELIVERY=gmail needs GMAIL_FROM.")
        if self.payments_provider == "upi":
            if not self.upi_id:
                raise RuntimeError("PAYMENTS_PROVIDER=upi needs UPI_ID.")
            return
        if self.payments_provider != "razorpay":
            raise RuntimeError("PAYMENTS_PROVIDER must be razorpay or upi outside development.")
        if not (self.razorpay_key_id and self.razorpay_key_secret and self.razorpay_webhook_secret):
            raise RuntimeError("Set RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET and RAZORPAY_WEBHOOK_SECRET.")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
