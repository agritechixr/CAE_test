"""The public contact form: every field required, saved for admins, emailed to the inbox when SMTP is set."""
from app.contact import notice
from app.core.config import Settings
from tests.test_questions import admin  # noqa: F401  (fixture)

GOOD = {"name": "Ravi Kumar", "phone": "+91 98765 43210", "email": "Ravi@Example.com",
        "message": "Do you have tests for ICAR PG in Hindi?", "page": "/exams"}


def test_every_field_is_required(client):
    for field in ("name", "phone", "email", "message"):
        body = {k: v for k, v in GOOD.items() if k != field}
        assert client.post("/api/v1/contact", json=body).status_code == 422, field
    assert client.post("/api/v1/contact", json={**GOOD, "phone": "12345"}).status_code == 422
    assert client.post("/api/v1/contact", json={**GOOD, "email": "not-an-email"}).status_code == 422
    assert client.post("/api/v1/contact", json={**GOOD, "message": "   "}).status_code == 422


def test_message_is_saved_and_admin_marks_it_handled(admin):
    c = admin["client"]
    r = c.post("/api/v1/contact", json=GOOD)
    assert r.status_code == 201, r.text
    c.post("/api/v1/contact", json={**GOOD, "website": "http://spam"})  # bot: silently dropped
    page = c.get("/api/v1/admin/messages").json()
    assert page["total"] == 1 and page["open"] == 1
    m = page["items"][0]
    assert (m["name"], m["phone"], m["email"]) == ("Ravi Kumar", "9876543210", "ravi@example.com")
    assert c.patch(f"/api/v1/admin/messages/{m['id']}", json={"handled": True}).json()["handled"] is True
    assert c.get("/api/v1/admin/messages").json()["total"] == 0
    assert c.get("/api/v1/admin/messages?handled=true").json()["total"] == 1


def test_students_cannot_read_messages(client):
    assert client.get("/api/v1/admin/messages").status_code in (401, 403)


def test_notice_email_goes_to_the_inbox_with_reply_to_the_sender():
    s = Settings(smtp_host="smtp.example.com", smtp_from="Site <site@example.com>", smtp_username="box@example.com",
                 smtp_password="")
    msg = notice(s, "Ravi Kumar", "9876543210", "ravi@example.com", "Hello there", "/")
    assert msg["To"] == "box@example.com" and msg["Reply-To"] == "ravi@example.com"
    assert "9876543210" in msg.get_content()
    assert notice(Settings(smtp_host=""), "R", "9", "r@example.com", "Hi", None) is None
