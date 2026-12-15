from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


DEV_SECRET_KEY = "dev-only-insecure-secret-key-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Agricultural Engineering Mock Test Platform"
    environment: str = "development"
    database_url: str = "postgresql+psycopg://agri:agri@localhost:5432/agri"
    # Comma-separated list of allowed browser origins.
    cors_origins: str = "http://localhost:3000"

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
    session_days: int = 7
    otp_ttl_seconds: int = 300  # an OTP is valid for 5 minutes
    otp_resend_seconds: int = 60  # wait before another OTP can be requested
    otp_max_attempts: int = 5  # wrong entries before the OTP is cancelled
    otp_max_sends_per_window: int = 5  # OTPs per account per 15 minutes
    # "console" prints OTPs to the server log (development only).
    otp_delivery: str = "console"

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

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
