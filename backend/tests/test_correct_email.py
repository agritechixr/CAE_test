"""A mistyped sign-up email is put right on the code page, only for accounts nobody has ever logged in to."""
import pytest

from tests.conftest import ALICE

URL = "/api/v1/auth/email/correct"
BOB = {"name": "Bob Singh", "email": "bob@example.com", "phone": "9876500001", "password": "secret123"}


@pytest.fixture()
def c(env):
    assert env["client"].post("/api/v1/auth/signup", json={**ALICE, "email": "asah@example.com"}).status_code == 201
    return env["client"]


def fix(c, identifier="asah@example.com", password="secret123", new_email="Asha@Example.com"):
    return c.post(URL, json={"identifier": identifier, "password": password, "new_email": new_email})


def ask(c, identifier):
    return c.post("/api/v1/auth/otp/request", json={"identifier": identifier})


def enter(c, identifier, code):
    return c.post("/api/v1/auth/otp/verify", json={"identifier": identifier, "otp": code})


@pytest.mark.parametrize("identifier", ["asah@example.com", "9876543210"])
def test_the_code_goes_to_the_corrected_address_and_the_old_code_stops(env, c, identifier):
    first = ask(c, "asah@example.com").json()
    assert first["can_correct_email"] is True
    user = env["store"].find(email="asah@example.com")
    r = fix(c, identifier)  # at once, without waiting a minute for the next code
    assert r.status_code == 200, r.text
    assert env["sender"].sent[-1][:2] == ("email", "asha@example.com")
    assert env["store"].find(email="asah@example.com") is None
    changed = env["store"].get(user.id)
    assert (changed.email, changed.email_verified_at, changed.phone) == ("asha@example.com", "", user.phone)
    new = env["sender"].sent[-1][2]
    if first["dev_otp"] != new:
        assert enter(c, "asha@example.com", first["dev_otp"]).status_code == 401
    out = enter(c, "asha@example.com", new)
    assert out.status_code == 200 and out.json()["id"] == user.id and out.json()["email_verified"]


def test_wrong_password_changes_nothing_and_guessing_is_stopped(env, c):
    for _ in range(5):
        assert fix(c, password="wrong-pass1").status_code == 403
    assert fix(c).status_code == 429  # even the right password now waits
    assert env["store"].find(email="asah@example.com") and not env["sender"].sent
    env["clock"].now += 15 * 60 + 1
    assert fix(c).status_code == 200


def test_a_confirmed_account_or_an_admin_cannot_be_changed_here(env, c):
    code = ask(c, "asah@example.com").json()["dev_otp"]
    assert enter(c, "asah@example.com", code).status_code == 200
    c.post("/api/v1/auth/logout")
    assert fix(c).status_code == 409 and fix(c, password="wrong-pass1").status_code == 409  # says nothing about the password
    env["clock"].now += 61
    assert ask(c, "asah@example.com").json()["can_correct_email"] is False
    assert c.post("/api/v1/auth/signup", json=BOB).status_code == 201
    env["store"].update(env["store"].find(email="bob@example.com").id, role="admin")
    assert fix(c, "bob@example.com", new_email="new@example.com").status_code == 409


def test_an_address_in_use_the_same_one_or_a_bad_one_is_refused(env, c):
    assert c.post("/api/v1/auth/signup", json=BOB).status_code == 201
    assert fix(c, new_email="BOB@example.com").status_code == 409
    assert fix(c, new_email="asah@example.com").status_code == 409
    assert fix(c, new_email="not-an-email").status_code == 422
    assert fix(c, "nobody@example.com").status_code == 404
    assert not env["sender"].sent


def test_a_failed_send_leaves_the_account_as_it_was(env, c, monkeypatch):
    from app.auth.delivery import OtpDeliveryError

    def fail(*_):
        raise OtpDeliveryError("Could not send the OTP email.")
    monkeypatch.setattr(env["sender"], "send", fail)
    assert fix(c).status_code == 503
    assert env["store"].find(email="asah@example.com") and env["store"].find(email="asha@example.com") is None


def test_a_password_reset_code_sent_to_the_wrong_address_stops_working(env, c):
    code = c.post("/api/v1/auth/password/forgot", json={"identifier": "asah@example.com"}).json()["dev_otp"]
    assert fix(c).status_code == 200
    r = c.post("/api/v1/auth/password/reset", json={"identifier": "asha@example.com", "otp": code, "new_password": "other1234"})
    assert r.status_code == 401
