import csv
import threading

import pytest
from fastapi.testclient import TestClient

from app.auth.csv_store import CsvUserStore, DuplicateUserError
from app.auth.deps import get_otp_sender, get_otp_service, get_session_signer, get_user_store
from app.auth.otp import OtpExpiredError, OtpLockedError, OtpService
from app.auth.security import SessionSigner, verify_password
from app.auth.validation import normalize_name, normalize_phone
from app.core.config import Settings, get_settings
from app.main import app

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
def env(tmp_path):
    store = CsvUserStore(tmp_path / "users.csv")
    clock = FakeClock()
    otp = OtpService(SECRET, ttl_seconds=300, resend_seconds=60, max_attempts=3, max_sends_per_window=5, clock=clock)
    sender = RecordingSender()
    settings = Settings(secret_key=SECRET, environment="development")
    app.dependency_overrides.update({
        get_user_store: lambda: store,
        get_otp_service: lambda: otp,
        get_otp_sender: lambda: sender,
        get_session_signer: lambda: SessionSigner(SECRET),
        get_settings: lambda: settings,
    })
    yield {"client": TestClient(app), "store": store, "clock": clock, "sender": sender, "settings": settings}
    app.dependency_overrides.clear()


def signup(client, **overrides):
    return client.post("/api/v1/auth/signup", json={**ALICE, **overrides})


def login(client, identifier):
    sent = client.post("/api/v1/auth/otp/request", json={"identifier": identifier})
    assert sent.status_code == 200, sent.text
    return client.post("/api/v1/auth/otp/verify", json={"identifier": identifier, "otp": sent.json()["dev_otp"]})


# --- signup ---

def test_signup_saves_normalised_user_with_hashed_password(env):
    r = signup(env["client"])
    assert r.status_code == 201, r.text
    assert r.json()["user"]["email"] == "asha@example.com"
    assert r.json()["user"]["phone"] == "9876543210"

    with open(env["store"].path, newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1
    assert rows[0]["name"] == "Asha Kumari"
    assert "secret123" not in env["store"].path.read_text()
    assert rows[0]["password_hash"].startswith("$argon2id$")
    assert verify_password(rows[0]["password_hash"], "secret123")


def test_signup_rejects_duplicates(env):
    assert signup(env["client"]).status_code == 201
    dup_email = signup(env["client"], phone="9123456789")
    assert dup_email.status_code == 409 and "email" in dup_email.json()["detail"]
    dup_phone = signup(env["client"], email="other@example.com", phone="09876543210")
    assert dup_phone.status_code == 409 and "mobile" in dup_phone.json()["detail"]


@pytest.mark.parametrize("field,value", [
    ("email", "not-an-email"),
    ("email", "=cmd|x@example.com"),  # spreadsheet formula injection
    ("phone", "12345"),
    ("phone", "5876543210"),  # Indian mobiles start with 6-9
    ("password", "short1"),
    ("password", "onlyletters"),
    ("name", "=HYPERLINK(\"x\")"),  # spreadsheet formula injection
    ("name", "A"),
])
def test_signup_validation(env, field, value):
    assert signup(env["client"], **{field: value}).status_code == 422


def test_name_and_phone_normalisation():
    assert normalize_name("  राहुल   कुमार ") == "राहुल कुमार"
    assert normalize_name("O'Brien-Smith Jr.") == "O'Brien-Smith Jr."
    for raw in ["9876543210", "+919876543210", "919876543210", "09876543210", "98765-43210"]:
        assert normalize_phone(raw) == "9876543210"


# --- OTP login ---

@pytest.mark.parametrize("identifier,channel", [("asha@example.com", "email"), ("98765 43210", "phone")])
def test_login_with_email_or_phone_and_otp(env, identifier, channel):
    signup(env["client"])
    r = login(env["client"], identifier)
    assert r.status_code == 200, r.text
    assert r.json()[f"{channel}_verified"] is True
    assert env["sender"].sent[-1][0] == channel

    me = env["client"].get("/api/v1/auth/me")
    assert me.status_code == 200 and me.json()["name"] == "Asha Kumari"
    assert env["store"].find(email="asha@example.com").last_login_at

    assert env["client"].post("/api/v1/auth/logout").status_code == 204
    assert env["client"].get("/api/v1/auth/me").status_code == 401


def test_otp_request_masks_destination(env):
    signup(env["client"])
    body = env["client"].post("/api/v1/auth/otp/request", json={"identifier": "9876543210"}).json()
    assert body["destination"] == "******3210"
    assert body["channel"] == "phone"


def test_unknown_account(env):
    r = env["client"].post("/api/v1/auth/otp/request", json={"identifier": "nobody@example.com"})
    assert r.status_code == 404


def test_wrong_otp_counts_down_then_locks(env):
    signup(env["client"])
    c = env["client"]
    code = c.post("/api/v1/auth/otp/request", json={"identifier": "asha@example.com"}).json()["dev_otp"]
    wrong = "000000" if code != "000000" else "111111"
    r1 = c.post("/api/v1/auth/otp/verify", json={"identifier": "asha@example.com", "otp": wrong})
    assert r1.status_code == 401 and "2 attempt" in r1.json()["detail"]
    c.post("/api/v1/auth/otp/verify", json={"identifier": "asha@example.com", "otp": wrong})
    r3 = c.post("/api/v1/auth/otp/verify", json={"identifier": "asha@example.com", "otp": wrong})
    assert "Too many incorrect attempts" in r3.json()["detail"]
    # Even the right code no longer works.
    r4 = c.post("/api/v1/auth/otp/verify", json={"identifier": "asha@example.com", "otp": code})
    assert r4.status_code == 401
    assert c.get("/api/v1/auth/me").status_code == 401


def test_otp_expires_and_is_single_use(env):
    signup(env["client"])
    c = env["client"]
    code = c.post("/api/v1/auth/otp/request", json={"identifier": "asha@example.com"}).json()["dev_otp"]
    env["clock"].now += 301
    r = c.post("/api/v1/auth/otp/verify", json={"identifier": "asha@example.com", "otp": code})
    assert r.status_code == 401 and "expired" in r.json()["detail"]

    env["clock"].now += 60
    assert login(c, "asha@example.com").status_code == 200
    env["clock"].now += 60
    reuse = c.post("/api/v1/auth/otp/verify", json={"identifier": "asha@example.com", "otp": env["sender"].sent[-1][2]})
    assert reuse.status_code == 401


def test_resend_cooldown_and_window_limit(env):
    signup(env["client"])
    c = env["client"]
    ask = lambda: c.post("/api/v1/auth/otp/request", json={"identifier": "asha@example.com"})  # noqa: E731
    assert ask().status_code == 200
    too_soon = ask()
    assert too_soon.status_code == 429 and int(too_soon.headers["Retry-After"]) > 0
    for _ in range(4):
        env["clock"].now += 61
        assert ask().status_code == 200
    env["clock"].now += 61
    assert ask().status_code == 429  # 5 per 15 minutes
    env["clock"].now += 15 * 60
    assert ask().status_code == 200


def test_new_otp_replaces_old_one(env):
    signup(env["client"])
    c = env["client"]
    first = c.post("/api/v1/auth/otp/request", json={"identifier": "asha@example.com"}).json()["dev_otp"]
    env["clock"].now += 61
    second = c.post("/api/v1/auth/otp/request", json={"identifier": "asha@example.com"}).json()["dev_otp"]
    if first != second:
        r = c.post("/api/v1/auth/otp/verify", json={"identifier": "asha@example.com", "otp": first})
        assert r.status_code == 401
    assert c.post("/api/v1/auth/otp/verify", json={"identifier": "asha@example.com", "otp": second}).status_code == 200


def test_otp_never_returned_outside_development(env):
    signup(env["client"])
    env["settings"].environment = "production"
    body = env["client"].post("/api/v1/auth/otp/request", json={"identifier": "asha@example.com"}).json()
    assert body["dev_otp"] is None
    assert env["sender"].sent  # still delivered through the sender


def test_disabled_account_cannot_log_in(env):
    user = signup(env["client"]).json()["user"]
    env["store"].update(user["id"], is_active=False)
    r = env["client"].post("/api/v1/auth/otp/request", json={"identifier": "asha@example.com"})
    assert r.status_code == 403


def test_tampered_session_cookie_rejected(env):
    signup(env["client"])
    login(env["client"], "asha@example.com")
    env["client"].cookies.set("session", env["client"].cookies.get("session") + "x")
    assert env["client"].get("/api/v1/auth/me").status_code == 401


def test_production_requires_real_secret_and_otp_provider():
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        Settings(environment="production").check_production_safety()
    with pytest.raises(RuntimeError, match="OTP_DELIVERY"):
        Settings(environment="production", secret_key="x" * 40).check_production_safety()


# --- CSV store ---

def test_csv_store_concurrent_signups_do_not_lose_rows(tmp_path):
    store = CsvUserStore(tmp_path / "users.csv")

    def make(i):
        store.create(name=f"User {chr(65 + i % 26)}", email=f"u{i}@example.com",
                     phone=f"9{i:09d}", password_hash="h")

    threads = [threading.Thread(target=make, args=(i,)) for i in range(40)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(store.all()) == 40
    with pytest.raises(DuplicateUserError):
        store.create(name="Dup", email="u1@example.com", phone="9999999999", password_hash="h")


def test_otp_service_unit():
    clock = FakeClock()
    svc = OtpService(SECRET, ttl_seconds=10, resend_seconds=1, max_attempts=1, clock=clock)
    code = svc.issue("u1", "email")
    assert len(code) == 6 and code.isdigit()
    with pytest.raises(OtpLockedError):
        svc.verify("u1", "999999" if code != "999999" else "888888")
    with pytest.raises(OtpExpiredError):
        svc.verify("u1", code)
