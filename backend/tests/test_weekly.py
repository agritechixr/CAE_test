"""The weekly student email: new tests in their exams, weak chapters, notices; once a week; one-click unsubscribe."""
from urllib.parse import parse_qs, urlparse

from app import weekly
from app.core import clock
from app.core.config import Settings
from app.models import ExamNotice
from tests.test_mock_tests import admin, bank, build_test, publish, student, take, tick  # noqa: F401  (fixtures)

PRIYA = {"name": "Priya Sharma", "email": "priya@mail.test", "phone": "+91 94444 44444", "password": "secret123"}


def test_weekly_email_new_tests_weak_chapters_and_unsubscribe(bank, db, tick, monkeypatch):
    monkeypatch.setattr(weekly, "NO_MAIL_DOMAINS", ("@example.com",))
    store = bank["env"]["store"]
    settings = Settings(**{**bank["env"]["settings"].model_dump(), "smtp_host": "smtp.test",
                           "smtp_from": "site@mail.test", "site_url": "https://site.example"})
    c = student(bank, PRIYA)
    me = store.find(email="priya@mail.test")
    store.update(me.id, exam_codes="GATE_AG")
    t = publish(bank, build_test(bank, title="Full mock 7"))
    take(c, t["slug"], mcq=[1], msq=[1], nat="9")  # all wrong: the chapter is weak
    db.add(ExamNotice(source="manual", exam_code="GATE_AG", title="GATE 2027 admit card", url="https://gate.example/a",
                      status="approved", relevant=True, decided_at=clock.now()))
    db.add(ExamNotice(source="manual", exam_code="GATE_AG", title="Not approved", url="https://x.example",
                      status="pending"))
    db.commit()

    sent = []
    send = lambda s, msg: sent.append(msg) or True  # noqa: E731
    counts = weekly.run(db, settings, store, send=send, gap=0)
    assert counts["sent"] == 1 and len(sent) == 1, counts
    msg = sent[0]
    body = msg.get_body(("plain",)).get_content()
    assert msg["To"] == "priya@mail.test" and msg["Subject"].endswith("1 new test")
    assert "Full mock 7" in body and "Chapters to work on" in body and "GATE 2027 admit card" in body
    assert "Not approved" not in body and "https://site.example/mock-tests/GATE_AG" in body
    assert msg["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"

    # Never twice in a week.
    assert weekly.run(db, settings, store, send=send, gap=0)["skipped"] == 1 and len(sent) == 1

    # The unsubscribe link works without a login; a changed token does not.
    q = {k: v[0] for k, v in parse_qs(urlparse(msg["List-Unsubscribe"].strip("<>")).query).items()}
    assert bank["client"].post("/api/v1/email/unsubscribe", params={**q, "t": "0" * 32}).status_code == 404
    r = bank["client"].post("/api/v1/email/unsubscribe", params=q)
    assert r.status_code == 200 and r.json() == {"weekly": False, "first_name": "Priya"}
    assert bank["client"].get("/api/v1/email/weekly", params=q).json()["weekly"] is False
    tick.advance(days=8)
    assert weekly.run(db, settings, store, send=send, gap=0)["skipped"] == 1 and len(sent) == 1
    assert bank["client"].post("/api/v1/email/subscribe", params=q).json()["weekly"] is True

    # A week later, no new test and no new notice: the weak chapter alone is still worth a reminder.
    assert weekly.run(db, settings, store, send=send, gap=0)["sent"] == 1
    assert "new test" not in sent[-1]["Subject"]


def test_without_chosen_exams_the_exams_of_their_tests_count(bank, db, monkeypatch):
    monkeypatch.setattr(weekly, "NO_MAIL_DOMAINS", ())
    c = student(bank, PRIYA)
    t = publish(bank, build_test(bank, title="Full mock 8"))
    take(c, t["slug"], mcq=[0])
    w = weekly.collect(db, bank["env"]["store"].find(email="priya@mail.test"))
    assert w.exams == ["GATE AG"] and [x[2] for x in w.new_tests] == ["Full mock 8"]


def test_test_accounts_never_get_the_weekly_email(bank):
    student(bank, {**PRIYA, "email": "ravi@example.com"})
    assert weekly.recipients(bank["env"]["store"]) == []  # @example.com addresses never receive mail
