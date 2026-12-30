import os

os.environ.setdefault("DATABASE_URL", "sqlite://")
# Tests must not depend on the developer's backend/.env (environment variables win over it).
os.environ.update(DOCUMENTS_STORAGE="local", GDRIVE_FOLDER_ID="", PAYMENTS_PROVIDER="fake", ENVIRONMENT="development",
                  RATE_LIMITS="false")
os.environ["OCR_COMMAND"] = "/nonexistent/agri-ocr"  # tests never run the real OCR helper; they stub it

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import CsvUserStore
from app.auth.deps import get_audit_log, get_otp_sender, get_otp_service, get_session_signer, get_user_store
from app.auth.otp import OtpService
from app.auth.security import SessionSigner
from app.core.config import Settings, get_settings

# Tests never read the server's backend/.env (live email, keys, testing-account lists): only defaults and
# what each test passes.
Settings.model_config["env_file"] = None
get_settings.cache_clear()
from app.core.db import get_db
from app.main import app
from app.models import Base
from app.seed.run import seed


@pytest.fixture(autouse=True)
def no_live_telegram_files(tmp_path, monkeypatch):
    """Tests never read or write the live bot's own records."""
    from app import telegram
    monkeypatch.setattr(telegram, "STATE_FILE", tmp_path / "telegram_state.json")
    monkeypatch.setattr(telegram, "SHARED_FILE", tmp_path / "telegram_shared.json")


@pytest.fixture()
def db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    event.listen(engine, "connect", lambda c, _: c.execute("PRAGMA foreign_keys=ON"))
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    with Session() as s:
        seed(s)
        s.commit()
        yield s


@pytest.fixture()
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


SECRET = "test-secret-key-that-is-long-enough-1234"
ALICE = {"name": "Asha Kumari", "email": "Asha@Example.com", "phone": "+91 98765 43210", "password": "secret123"}


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class RecordingSender:
    def __init__(self):
        self.sent: list[tuple[str, str, str]] = []

    def send(self, channel, destination, code):
        self.sent.append((channel, destination, code))


@pytest.fixture()
def env(tmp_path, db):
    store = CsvUserStore(tmp_path / "users.csv")
    clock = FakeClock()
    otp = OtpService(SECRET, ttl_seconds=300, resend_seconds=60, max_attempts=3, max_sends_per_window=5, clock=clock)
    sender = RecordingSender()
    # Delivery settings are pinned so tests never depend on (or send through) the server's backend/.env.
    settings = Settings(secret_key=SECRET, environment="development", media_dir=str(tmp_path / "media"),
                        otp_delivery="console", otp_show_code_only_for="", smtp_password="",
                        documents_dir=str(tmp_path / "documents"),
                        early_free_students=0)  # off unless a test turns it on (tests/test_early_free.py)
    audit = CsvAuditLog(tmp_path / "audit_log.csv")
    app.dependency_overrides.update({
        get_db: lambda: db,
        get_audit_log: lambda: audit,
        get_user_store: lambda: store,
        get_otp_service: lambda: otp,
        get_otp_sender: lambda: sender,
        get_session_signer: lambda: SessionSigner(SECRET),
        get_settings: lambda: settings,
    })
    yield {"client": TestClient(app), "store": store, "clock": clock, "sender": sender, "settings": settings,
           "audit": audit}
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def _no_daily_free_mock(monkeypatch):
    """Today's free GATE AG mock would unlock a paid test in every test that makes one; tests about it turn it on."""
    from app.mocktests import daily
    monkeypatch.setattr(daily, "EXAM", "__none__")
