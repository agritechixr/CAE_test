"""Forgot password, verification, profile, exam selection and admin access."""
from app.auth import manage
from app.auth.security import verify_password
from tests.conftest import ALICE

BOB = {"name": "Bikash Singh", "email": "bikash@example.com", "phone": "9123456780", "password": "another123"}


def signup_and_login(env, data=ALICE, identifier=None):
    c = env["client"]
    assert c.post("/api/v1/auth/signup", json=data).status_code == 201
    ident = identifier or data["email"]
    code = c.post("/api/v1/auth/otp/request", json={"identifier": ident}).json()["dev_otp"]
    env["clock"].now += 61  # past the resend cooldown for later OTPs
    r = c.post("/api/v1/auth/otp/verify", json={"identifier": ident, "otp": code})
    assert r.status_code == 200, r.text
    return r.json()


def otp_for(env, path, body):
    r = env["client"].post(path, json=body)
    assert r.status_code == 200, r.text
    env["clock"].now += 61
    return r.json()["dev_otp"]


# --- forgot / reset password ---

def test_forgot_password_resets_and_logs_out_everywhere(env):
    signup_and_login(env)
    c = env["client"]
    code = otp_for(env, "/api/v1/auth/password/forgot", {"identifier": "9876543210"})
    r = c.post("/api/v1/auth/password/reset",
               json={"identifier": "9876543210", "otp": code, "new_password": "brandnew99"})
    assert r.status_code == 200
    user = env["store"].find(email="asha@example.com")
    assert verify_password(user.password_hash, "brandnew99")
    assert user.phone_verified_at  # the OTP went to the phone
    assert c.get("/api/v1/me").status_code == 401  # old session revoked
    assert env["audit"].entries()[-1]["action"] == "password.reset"


def test_login_otp_cannot_be_used_to_reset_password(env):
    signup_and_login(env)
    c = env["client"]
    login_code = otp_for(env, "/api/v1/auth/otp/request", {"identifier": "asha@example.com"})
    r = c.post("/api/v1/auth/password/reset",
               json={"identifier": "asha@example.com", "otp": login_code, "new_password": "brandnew99"})
    assert r.status_code == 401


def test_reset_rejects_weak_password(env):
    signup_and_login(env)
    code = otp_for(env, "/api/v1/auth/password/forgot", {"identifier": "asha@example.com"})
    r = env["client"].post("/api/v1/auth/password/reset",
                           json={"identifier": "asha@example.com", "otp": code, "new_password": "weak"})
    assert r.status_code == 422


# --- profile ---

def test_update_name(env):
    signup_and_login(env)
    r = env["client"].patch("/api/v1/me", json={"name": "  Asha   K  "})
    assert r.json()["name"] == "Asha K"
    assert env["client"].patch("/api/v1/me", json={"name": "=1+1"}).status_code == 422


def test_change_password_needs_current_password_and_keeps_this_session(env):
    signup_and_login(env)
    c = env["client"]
    bad = c.post("/api/v1/me/password", json={"current_password": "wrong", "new_password": "newpass123"})
    assert bad.status_code == 403
    ok = c.post("/api/v1/me/password", json={"current_password": "secret123", "new_password": "newpass123"})
    assert ok.status_code == 200
    assert c.get("/api/v1/me").status_code == 200  # fresh cookie for this device
    assert env["store"].find(email="asha@example.com").session_version == 1


def test_verify_phone_after_email_login(env):
    me = signup_and_login(env)
    assert me["email_verified"] and not me["phone_verified"]
    code = otp_for(env, "/api/v1/me/verify/request", {"kind": "phone"})
    r = env["client"].post("/api/v1/me/verify/confirm", json={"kind": "phone", "otp": code})
    assert r.json()["phone_verified"] is True
    again = env["client"].post("/api/v1/me/verify/request", json={"kind": "email"})
    assert again.status_code == 409  # already verified


def test_change_email_with_password_and_otp_to_new_address(env):
    signup_and_login(env)
    c = env["client"]
    no_pw = c.post("/api/v1/me/contact/request",
                   json={"kind": "email", "value": "new@example.com", "current_password": "nope"})
    assert no_pw.status_code == 403
    code = otp_for(env, "/api/v1/me/contact/request",
                   {"kind": "email", "value": "New@Example.com", "current_password": "secret123"})
    assert env["sender"].sent[-1][1] == "new@example.com"  # sent to the NEW address
    r = c.post("/api/v1/me/contact/confirm", json={"kind": "email", "otp": code})
    assert r.status_code == 200 and r.json()["email"] == "new@example.com" and r.json()["email_verified"]
    assert env["store"].find(email="asha@example.com") is None
    assert env["audit"].entries()[-1]["action"] == "email.change"


def test_cannot_take_another_users_phone(env):
    signup_and_login(env, BOB)
    env["client"].post("/api/v1/auth/logout")
    signup_and_login(env)
    r = env["client"].post("/api/v1/me/contact/request",
                           json={"kind": "phone", "value": BOB["phone"], "current_password": "secret123"})
    assert r.status_code == 409


def test_profile_requires_login(env):
    for method, path in [("get", "/api/v1/me"), ("patch", "/api/v1/me"), ("get", "/api/v1/me/exams"),
                         ("post", "/api/v1/me/password")]:
        assert getattr(env["client"], method)(path).status_code in (401, 422)
    assert env["client"].get("/api/v1/me").status_code == 401


# --- exam selection ---

def test_select_exams_and_primary(env):
    signup_and_login(env)
    c = env["client"]
    assert c.get("/api/v1/me/exams").json() == {"primary_exam": None, "examinations": []}
    r = c.put("/api/v1/me/exams", json={"exam_codes": ["gate_ag", "CWC_MT_TECH", "GATE_AG"],
                                        "primary_exam": "CWC_MT_TECH"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["primary_exam"] == "CWC_MT_TECH"
    assert [e["code"] for e in body["examinations"]] == ["GATE_AG", "CWC_MT_TECH"]
    assert body["examinations"][0]["category"] == "General examinations"
    assert env["store"].find(email="asha@example.com").exam_codes == "GATE_AG;CWC_MT_TECH"
    assert c.get("/api/v1/me").json()["exam_codes"] == ["GATE_AG", "CWC_MT_TECH"]


def test_select_exams_validation(env):
    signup_and_login(env)
    c = env["client"]
    assert c.put("/api/v1/me/exams", json={"exam_codes": ["NOPE"]}).status_code == 422
    assert c.put("/api/v1/me/exams", json={"exam_codes": ["UPSC_IES"]}).status_code == 422  # inactive
    assert c.put("/api/v1/me/exams", json={"exam_codes": ["GATE_AG"], "primary_exam": "ICAR_PG"}).status_code == 422
    first_is_primary = c.put("/api/v1/me/exams", json={"exam_codes": ["BPSC_AE", "GATE_AG"]}).json()
    assert first_is_primary["primary_exam"] == "BPSC_AE"
    assert c.put("/api/v1/me/exams", json={"exam_codes": []}).json()["examinations"] == []


# --- roles and admin ---

# --- "Your paper" ---

def test_home_paper_saved_on_the_account(env):
    signup_and_login(env)
    c = env["client"]
    assert c.get("/api/v1/me").json()["home_path"] is None
    r = c.put("/api/v1/me/home", json={"path": "/exams/ICAR_T3_T4/mains-paper-ii", "label": "  ICAR T-3/T-4 ›  Mains "})
    assert r.status_code == 200, r.text
    assert r.json()["home_path"] == "/exams/ICAR_T3_T4/mains-paper-ii"
    assert r.json()["home_label"] == "ICAR T-3/T-4 › Mains"
    assert env["store"].find(email="asha@example.com").home_path == "/exams/ICAR_T3_T4/mains-paper-ii"
    assert c.delete("/api/v1/me/home").json()["home_path"] is None


def test_home_paper_only_takes_paths_on_this_site(env):
    signup_and_login(env)
    c = env["client"]
    for path in ["https://evil.example/exams/X", "//evil.example", "/exams/GATE_AG/../admin", "/admin", "/exams/gate_ag",
                 "/exams/GATE_AG/a/b/c"]:
        assert c.put("/api/v1/me/home", json={"path": path, "label": "x"}).status_code == 422, path
    assert c.put("/api/v1/me/home", json={"path": "/exams/GATE_AG", "label": "   "}).status_code == 422
    c.post("/api/v1/auth/logout")
    assert c.put("/api/v1/me/home", json={"path": "/exams/GATE_AG", "label": "GATE"}).status_code == 401


def make_admin(env, email):
    user = env["store"].find(email=email)
    env["store"].update(user.id, role="admin")


def test_students_cannot_use_admin_api(env):
    signup_and_login(env)
    assert env["client"].get("/api/v1/admin/users").status_code == 403


def test_admin_lists_searches_and_never_sees_password_hashes(env):
    signup_and_login(env, BOB)
    env["client"].post("/api/v1/auth/logout")
    signup_and_login(env)
    make_admin(env, "asha@example.com")
    r = env["client"].get("/api/v1/admin/users")
    assert r.status_code == 200
    assert {u["email"] for u in r.json()} == {"asha@example.com", "bikash@example.com"}
    assert "password_hash" not in r.text and "argon2" not in r.text
    found = env["client"].get("/api/v1/admin/users", params={"q": "91234"}).json()
    assert [u["name"] for u in found] == ["Bikash Singh"]


def test_admin_deactivates_user_and_logs_them_out(env):
    from fastapi.testclient import TestClient

    from app.main import app

    bob_client = TestClient(app)
    bob_env = {**env, "client": bob_client}
    bob = signup_and_login(bob_env, BOB)
    assert bob_client.get("/api/v1/me").status_code == 200

    signup_and_login(env)
    make_admin(env, "asha@example.com")
    r = env["client"].patch(f"/api/v1/admin/users/{bob['id']}", json={"is_active": False})
    assert r.status_code == 200 and r.json()["is_active"] is False
    assert bob_client.get("/api/v1/me").status_code == 401
    assert bob_client.post("/api/v1/auth/otp/request", json={"identifier": BOB["email"]}).status_code == 403
    entry = env["audit"].entries()[-1]
    assert entry["action"] == "admin.user.update" and entry["target_id"] == bob["id"]


def test_admin_cannot_change_own_role(env):
    me = signup_and_login(env)
    make_admin(env, "asha@example.com")
    r = env["client"].patch(f"/api/v1/admin/users/{me['id']}", json={"role": "student"})
    assert r.status_code == 400


def test_make_admin_cli(env, monkeypatch, capsys):
    signup_and_login(env)
    monkeypatch.setattr(manage, "CsvUserStore", lambda _path: env["store"])
    monkeypatch.setattr(manage, "CsvAuditLog", lambda _path: env["audit"])
    assert manage.main(["make-admin", "Asha@example.com"]) == 0
    assert env["store"].find(email="asha@example.com").role == "admin"
    assert manage.main(["make-admin", "nobody@example.com"]) == 1
    assert "is now admin" in capsys.readouterr().out


def test_verify_email_right_after_otp_login(env):
    """A login OTP must not block an email-verification OTP straight afterwards."""
    c = env["client"]
    assert c.post("/api/v1/auth/signup", json=ALICE).status_code == 201
    code = c.post("/api/v1/auth/otp/request", json={"identifier": "9876543210"}).json()["dev_otp"]
    assert c.post("/api/v1/auth/otp/verify", json={"identifier": "9876543210", "otp": code}).status_code == 200
    r = c.post("/api/v1/me/verify/request", json={"kind": "email"})  # no clock change
    assert r.status_code == 200, r.text
    again = c.post("/api/v1/me/verify/request", json={"kind": "email"})
    assert again.status_code == 429  # resending the same OTP still waits


def test_send_limit_counts_all_purposes(env):
    signup_and_login(env)  # 1 send
    c = env["client"]
    for _ in range(4):  # 2..5, alternating purposes, no waiting needed between them
        assert c.post("/api/v1/me/verify/request", json={"kind": "phone"}).status_code == 200
        env["clock"].now += 61
    r = c.post("/api/v1/auth/password/forgot", json={"identifier": "asha@example.com"})
    assert r.status_code == 429
