"""Continue with Google: the token is really checked, and the right account is opened or made."""
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.auth.deps import get_google_verifier
from app.auth.google import GoogleUnavailable, GoogleVerifier
from app.main import app
from tests.conftest import ALICE

URL = "/api/v1/auth/google"
CLIENT = "test-client.apps.googleusercontent.com"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def token(key=KEY, **changes):
    now = int(time.time())
    claims = {"iss": "https://accounts.google.com", "aud": CLIENT, "sub": "1", "iat": now, "exp": now + 3600,
              "email": "Asha.K@gmail.com", "email_verified": True, "name": "Asha Kumari", **changes}
    return jwt.encode({k: v for k, v in claims.items() if v is not None}, key, algorithm="RS256")


@pytest.fixture()
def c(env):
    env["settings"].google_client_id = CLIENT
    app.dependency_overrides[get_google_verifier] = lambda: GoogleVerifier(CLIENT, key_for=lambda _: KEY.public_key())
    return env["client"]


def send(c, credential, phone=None):
    return c.post(URL, json={"credential": credential, "phone": phone})


def test_a_new_student_gives_the_mobile_number_once(env, c):
    r = send(c, token())
    assert r.status_code == 200 and r.json() == {"user": None, "needs_phone": True, "name": "Asha Kumari", "email": "asha.k@gmail.com"}
    assert env["store"].all() == [] and c.get("/api/v1/me").status_code == 401  # nothing saved, not logged in
    assert send(c, token(), "12345").status_code == 422
    r = send(c, token(), "+91 98765 43210")
    assert r.status_code == 200 and r.json()["user"]["email_verified"] and not r.json()["user"]["phone_verified"]
    assert c.get("/api/v1/me").json()["phone"] == "9876543210"
    c.post("/api/v1/auth/logout")
    assert send(c, token()).json()["user"]["id"] == env["store"].all()[0].id  # next time: straight in
    assert len(env["store"].all()) == 1 and not env["sender"].sent


def test_the_same_gmail_opens_the_existing_account_and_confirms_it(env, c):
    c.post("/api/v1/auth/signup", json={**ALICE, "email": "asha.k@gmail.com"})
    before = env["store"].all()[0]
    out = send(c, token()).json()["user"]
    after = env["store"].get(before.id)
    assert out["id"] == before.id and after.email_verified_at and after.last_login_at
    assert after.password_hash == before.password_hash and after.phone == before.phone


def test_a_mobile_number_in_use_or_a_disabled_account_is_refused(env, c):
    c.post("/api/v1/auth/signup", json=ALICE)
    r = send(c, token(), ALICE["phone"])
    assert r.status_code == 409 and "mobile number already exists" in r.json()["detail"]
    env["store"].update(env["store"].all()[0].id, email="asha.k@gmail.com", is_active=False)
    assert send(c, token()).status_code == 403 and c.get("/api/v1/me").status_code == 401


@pytest.mark.parametrize("bad", [
    {"key": OTHER_KEY}, {"aud": "someone-else.apps.googleusercontent.com"}, {"iss": "https://evil.example"},
    {"exp": int(time.time()) - 3600}, {"exp": None}, {"aud": None}, {"email_verified": False}, {"email_verified": "true"},
    {"email": None}, {"email": "=cmd@gmail.com"}, {"email": "asha@example.com"}, {"email": "a@gmail.com.evil.com"},
])
def test_a_token_that_cannot_be_trusted_is_refused(env, c, bad):
    assert send(c, token(**bad), "9876543210").status_code == 401
    assert env["store"].all() == []


def test_unsigned_and_shared_secret_tokens_are_refused(env, c):
    claims = jwt.decode(token(), options={"verify_signature": False})
    assert send(c, jwt.encode(claims, None, algorithm="none"), "9876543210").status_code == 401
    assert send(c, jwt.encode(claims, "x" * 40, algorithm="HS256"), "9876543210").status_code == 401
    assert send(c, "not a token, only some text", "9876543210").status_code == 401


def test_a_workspace_address_works(c):
    assert send(c, token(email="ravi@college.example", hd="college.example")).json()["needs_phone"]


def test_odd_google_names_do_not_stop_the_sign_up(env, c):
    assert send(c, token(name="=HYPERLINK(1)"), "9876543210").json()["user"]["name"] == "Student"


def test_owner_pages_still_need_the_email_code(env, c):
    env["settings"].owner_emails = "asha.k@gmail.com"
    send(c, token(), "9876543210")
    env["store"].update(env["store"].all()[0].id, role="admin")
    assert send(c, token()).status_code == 200
    assert c.get("/api/v1/admin/users").status_code == 200
    assert c.get("/api/v1/admin/owner/people").status_code == 403


def test_a_first_student_gets_the_free_place_with_google_too(env, c, monkeypatch):
    from app.commerce import early
    seen = []
    monkeypatch.setattr(early, "give", lambda db, user, n: seen.append(user.email))
    send(c, token(), "9876543210")
    assert seen == ["asha.k@gmail.com"]


def test_off_without_a_client_id_and_when_google_does_not_answer(env):
    c = env["client"]
    assert c.get(URL).json() == {"client_id": ""}
    assert send(c, token()).status_code == 404
    env["settings"].google_client_id = f" {CLIENT} "
    assert c.get(URL).json() == {"client_id": CLIENT}

    class Down:
        def verify(self, _):
            raise GoogleUnavailable
    app.dependency_overrides[get_google_verifier] = Down
    assert send(c, token()).status_code == 503


def test_a_google_sign_up_can_say_what_the_student_prepares_for(env, c):
    r = c.post(URL, json={"credential": token(), "phone": "9876543210", "preparing": "PSU"})
    assert r.status_code == 200 and r.json()["user"]["preparing"] == "PSU"
    assert env["store"].all()[0].preparing == "PSU"
