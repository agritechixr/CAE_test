"""The email that reminds a student of a test they left unfinished."""
import pytest

from app import unfinished_mail, weekly
from tests.test_mock_tests import STUDENTS, answers, bank, build_test, publish, student, tick  # noqa: F401
from tests.test_questions import admin  # noqa: F401


@pytest.fixture()
def mailbox(monkeypatch, bank):
    """Runs the job on the test's own accounts and database, with a fake mail server that only records."""
    monkeypatch.setattr(weekly, "NO_MAIL_DOMAINS", ())  # test accounts use @example.com
    env, db, sent = bank["env"], bank["db"], []
    settings = env["settings"].model_copy(update={"smtp_host": "smtp.test", "smtp_from": "tests@agri.test"})

    def go(state):
        return unfinished_mail.run(db, settings, env["store"], send=lambda s, m: sent.append(m) or True, gap=0,
                                   state=state)
    return go, sent


def test_a_test_left_a_day_ago_is_emailed_once_with_the_time_left(bank, tick, mailbox):
    go, sent = mailbox
    t = publish(bank, build_test(bank))  # 30 minutes
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    s.put(f"/api/v1/attempts/{paper['attempt_id']}/answers", json=answers(paper, mcq=[0]))
    state = {}
    tick.advance(hours=3)
    assert go(state)["sent"] == 0  # left only 3 hours ago: not yet
    tick.advance(hours=21)
    assert go(state) == {"sent": 1, "tests": 1, "failed": 0}
    body = sent[0].get_body(("plain",)).get_content()
    assert "30 min left" in sent[0]["Subject"] and "1 of 3 answered" in body
    assert f"/student/test/{paper['attempt_id']}" in body and "Stop these emails" in body
    assert go(state)["sent"] == 0 and len(sent) == 1  # once per test
    # The student comes back: the test is paused with its time, not submitted.
    assert s.get(f"/api/v1/attempts/{paper['attempt_id']}").json()["paused_at"] is not None


def test_no_email_after_a_week_or_for_a_submitted_test(bank, tick, mailbox):
    go, sent = mailbox
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    s.post(f"/api/v1/attempts/{paper['attempt_id']}/submit", json=answers(paper, mcq=[0]))
    tick.advance(days=1)
    assert go({})["sent"] == 0
    other = publish(bank, build_test(bank))
    paper = s.post(f"/api/v1/tests/{other['slug']}/start").json()
    tick.advance(days=8)
    assert go({})["sent"] == 0 and sent == []
