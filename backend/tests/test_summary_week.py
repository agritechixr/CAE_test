"""The daily summary's last-7-days section."""
from app import summary
from app.core import clock
from tests.test_mock_tests import STUDENTS, answers, bank, build_test, publish, student, tick  # noqa: F401
from tests.test_questions import admin  # noqa: F401


def test_the_week_counts_sign_ups_by_goal_and_how_tests_ended(bank, tick):
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    s.post(f"/api/v1/attempts/{paper['attempt_id']}/submit", json=answers(paper, mcq=[0]))
    other = student(bank, STUDENTS[1])
    other.post(f"/api/v1/tests/{t['slug']}/start")
    store = bank["env"]["store"]
    store.update(store.all()[-1].id, preparing="STATE_PCS")
    rows = dict(summary.week(bank["db"], [u for u in store.all() if u.role == "student"], clock.now()))
    assert "State PCS 1" in rows["New students"] and "Not said 1" in rows["New students"]
    assert rows["Tests started"].startswith("2: 1 submitted, 0 ran out of time, 1 still unfinished (50%")
    assert rows["Busiest exams"] == "GATE AG 2"
