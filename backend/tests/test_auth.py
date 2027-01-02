import csv
import threading

import pytest

from app.auth.csv_store import CsvUserStore, DuplicateUserError
from app.auth.otp import OtpExpiredError, OtpLockedError, OtpService
from app.auth.security import verify_password
from app.auth.validation import normalize_name, normalize_phone
from app.core.config import Settings
from tests.conftest import ALICE, SECRET, FakeClock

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


def test_signup_keeps_the_optional_preparing_for_choice(env):
    r = signup(env["client"], preparing="STATE_PCS")
    assert r.status_code == 201, r.text
    assert r.json()["user"]["preparing"] == "STATE_PCS"
    assert env["store"].find(email="asha@example.com").preparing == "STATE_PCS"
    other = signup(env["client"], email="ravi@example.com", phone="9876500000", preparing="")  # not chosen
    assert other.status_code == 201 and other.json()["user"]["preparing"] is None
    assert signup(env["client"], email="x@example.com", phone="9876500001", preparing="UPSC").status_code == 422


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

    me = env["client"].get("/api/v1/me")
    assert me.status_code == 200 and me.json()["name"] == "Asha Kumari"
    assert env["store"].find(email="asha@example.com").last_login_at

    assert env["client"].post("/api/v1/auth/logout").status_code == 204
    assert env["client"].get("/api/v1/me").status_code == 401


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
    assert c.get("/api/v1/me").status_code == 401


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


def test_code_shown_only_to_listed_testing_accounts(env):
    signup(env["client"])
    signup(env["client"], name="Ravi Kumar", email="ravi@example.com", phone="9876500001")
    env["settings"].otp_show_code_only_for = " ASHA@example.com "
    c = env["client"]
    assert c.post("/api/v1/auth/otp/request", json={"identifier": "asha@example.com"}).json()["dev_otp"]
    other = c.post("/api/v1/auth/otp/request", json={"identifier": "ravi@example.com"}).json()
    assert other["dev_otp"] is None and env["sender"].sent  # sent to the server log only
    # a listed mobile number matches however it is written
    env["clock"].now += 61  # past the resend wait
    env["settings"].otp_show_code_only_for = "+91 98765-00001"
    assert c.post("/api/v1/auth/otp/request", json={"identifier": "9876500001"}).json()["dev_otp"]


def test_disabled_account_cannot_log_in(env):
    user = signup(env["client"]).json()["user"]
    env["store"].update(user["id"], is_active=False)
    r = env["client"].post("/api/v1/auth/otp/request", json={"identifier": "asha@example.com"})
    assert r.status_code == 403


def test_tampered_session_cookie_rejected(env):
    signup(env["client"])
    login(env["client"], "asha@example.com")
    env["client"].cookies.set("session", env["client"].cookies.get("session") + "x")
    assert env["client"].get("/api/v1/me").status_code == 401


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


# --- OTP by email (production) ---

class FakeSmtp:
    sent: list = []

    def __init__(self, host, port, timeout=None):
        self.host = host

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self):
        pass

    def login(self, user, password):
        pass

    def send_message(self, msg):
        FakeSmtp.sent.append(msg)


def test_email_sender_and_phone_login_falls_back_to_email(env, monkeypatch):
    import smtplib

    from app.auth.delivery import SmtpOtpSender
    from app.auth.deps import get_otp_sender
    from app.main import app

    monkeypatch.setattr(smtplib, "SMTP", FakeSmtp)
    FakeSmtp.sent = []
    sender = SmtpOtpSender("smtp.example.in", 587, "u", "p", "no-reply@example.in", "AgriEngg Mock Tests")
    app.dependency_overrides[get_otp_sender] = lambda: sender
    c = env["client"]
    signup(c)
    r = c.post("/api/v1/auth/otp/request", json={"identifier": "98765 43210"})
    assert r.status_code == 200, r.text
    assert r.json()["channel"] == "email" and r.json()["destination"].endswith("@example.com")
    msg = FakeSmtp.sent[-1]
    assert msg["To"] == "asha@example.com" and "is your AgriEngg Mock Tests code" in msg["Subject"]
    code = msg["Subject"].split()[0]
    assert c.post("/api/v1/auth/otp/verify", json={"identifier": "98765 43210", "otp": code}).status_code == 200


def test_production_requires_smtp_settings_for_email():
    with pytest.raises(RuntimeError, match="SMTP_HOST"):
        Settings(environment="production", secret_key="x" * 40, otp_delivery="email").check_production_safety()


def test_otp_issued_by_one_worker_is_checked_by_another(tmp_path):
    """Production runs several API processes: they share pending OTPs through a locked file."""
    from app.auth.otp import OtpInvalidError, OtpService
    path = tmp_path / "otp_state.json"
    worker_a = OtpService(SECRET, state_path=path)
    worker_b = OtpService(SECRET, state_path=path)
    code = worker_a.issue("login:u1", "email")
    wrong = "000000" if code != "000000" else "111111"
    with pytest.raises(OtpInvalidError) as err:
        worker_b.verify("login:u1", wrong)
    assert err.value.attempts_left == 4  # the failed try was saved
    assert worker_b.verify("login:u1", code).channel == "email"
    assert code not in path.read_text()  # only hashes are stored
    with pytest.raises(Exception):
        worker_a.verify("login:u1", code)  # used once only


def test_with_email_delivery_listed_testers_see_the_code_and_are_not_emailed(env):
    signup(env["client"])
    signup(env["client"], name="Ravi Kumar", email="ravi@example.com", phone="9876500001")
    env["settings"].otp_delivery = "gmail"
    env["settings"].otp_show_code_only_for = "asha@example.com"
    c = env["client"]
    tester = c.post("/api/v1/auth/otp/request", json={"identifier": "asha@example.com"}).json()
    assert tester["dev_otp"] and not env["sender"].sent  # on screen only
    student = c.post("/api/v1/auth/otp/request", json={"identifier": "ravi@example.com"}).json()
    assert student["dev_otp"] is None and len(env["sender"].sent) == 1  # emailed, never shown


def test_gmail_sender_sends_the_code_through_the_gmail_api(tmp_path):
    import base64
    import json

    import httpx

    from app.auth.delivery import GmailOtpSender

    token = tmp_path / "gmail_token.json"
    token.write_text(json.dumps({"client_id": "id", "client_secret": "secret", "refresh_token": "refresh"}))
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json={"access_token": "access", "expires_in": 3600})
        return httpx.Response(200, json={"id": "1"})

    sender = GmailOtpSender(str(token), "AgriEngg Tests <site@gmail.com>", "AgriEngg Mock Tests",
                            client=httpx.Client(transport=httpx.MockTransport(handler)))
    sender.send("email", "student@example.com", "123456")
    sender.send("email", "student@example.com", "654321")
    assert [c.url.host for c in calls] == ["oauth2.googleapis.com", "gmail.googleapis.com", "gmail.googleapis.com"]
    assert calls[1].headers["authorization"] == "Bearer access"  # the token is reused
    raw = base64.urlsafe_b64decode(json.loads(calls[1].content)["raw"]).decode()
    assert "To: student@example.com" in raw and "123456 is your AgriEngg Mock Tests code" in raw


def test_a_login_is_renewed_after_a_day_so_regular_visitors_stay_logged_in(env, monkeypatch):
    import itsdangerous.timed as timed
    c = env["client"]
    signup(c)
    real = timed.time.time
    monkeypatch.setattr(timed.time, "time", lambda: real() - 2 * 86400)  # logged in two days ago
    assert login(c, "asha@example.com").headers["set-cookie"].count("Max-Age=2592000") == 1
    monkeypatch.setattr(timed.time, "time", real)
    renewed = c.get("/api/v1/me")
    assert renewed.status_code == 200 and "Max-Age=2592000" in renewed.headers["set-cookie"]
    again = c.get("/api/v1/me")  # the new cookie is fresh: no second renewal
    assert again.status_code == 200 and "set-cookie" not in again.headers


def test_otp_email_is_complete_so_it_is_less_likely_to_land_in_spam():
    from app.auth.delivery import otp_message
    msg = otp_message("AgriEngg Mock Tests <no-reply@example.in>", "AgriEngg Mock Tests", "asha@example.com", "123456")
    assert msg["Date"] and msg["Message-ID"].endswith("@example.in>")
    assert msg["Subject"] == "123456 is your AgriEngg Mock Tests code"
    parts = {p.get_content_type(): p.get_content() for p in msg.iter_parts()}
    assert "123456" in parts["text/plain"] and "123456" in parts["text/html"]
    assert "http" not in parts["text/plain"] and "<a " not in parts["text/html"]
    plain = otp_message("no-reply@example.in", "AgriEngg Mock Tests", "asha@example.com", "123456")
    assert plain["From"] == "AgriEngg Mock Tests <no-reply@example.in>"
