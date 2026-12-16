"""Free demo tests: a few questions of a paid test, open to every student; the full test needs a pack."""
from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app
from app.mocktests import demo as demos
from tests.test_commerce import buy, key, make_series, pay  # noqa: F401
from tests.test_mock_tests import STUDENTS, answers, bank, build_test, publish, student, tick  # noqa: F401  (fixtures)
from tests.test_questions import admin  # noqa: F401  (fixture)


def test_share_and_pick_spread_questions_over_sections():
    assert demos._share([65], 20) == [20]
    assert demos._share([10, 55], 20) == [3, 17]
    assert sum(demos._share([3, 3, 3], 4)) == 4
    assert demos._share([1, 100], 20)[0] <= 1


def _paid_test_with_demo(bank):
    c = bank["client"]
    tid = build_test(bank, title="GATE AG 2020 paper", kind="previous_year", pyq_year=2020, is_free=False,
                     duration_minutes=180)
    full = publish(bank, tid)
    r = c.post(f"/api/v1/admin/tests/{tid}/demo?size=2")
    assert r.status_code == 200, r.text
    return tid, full, r.json()


def test_demo_is_free_and_the_full_test_needs_the_pack(bank, tick):
    tid, full, demo = _paid_test_with_demo(bank)
    assert demo["is_free"] and demo["status"] == "published" and demo["demo_of_id"] == tid
    assert demo["question_count"] == 2 and demo["duration_minutes"] == 120  # 180 * 2/3, rounded up to 5
    pack = make_series(bank, [tid])

    # Anyone: the full test is listed once, with its demo and the pack that unlocks it.
    cards = TestClient(app).get("/api/v1/catalog/tests").json()
    assert [c["slug"] for c in cards] == [full["slug"]]
    assert cards[0]["demo"]["slug"] == demo["slug"] and cards[0]["demo"]["question_count"] == 2
    assert cards[0]["unlock_with"][0]["slug"] == pack["slug"]

    s = student(bank, STUDENTS[0])
    mine = s.get("/api/v1/tests?exam=GATE_AG").json()
    assert [t["slug"] for t in mine] == [full["slug"]]
    assert mine[0]["locked"] and mine[0]["demo"]["slug"] == demo["slug"]
    assert s.post(f"/api/v1/tests/{full['slug']}/start").status_code == 403

    # The demo: free to take, and it points back to the full test and the pack.
    info = s.get(f"/api/v1/tests/{demo['slug']}").json()
    assert info["full_test"]["slug"] == full["slug"] and info["unlock_with"][0]["slug"] == pack["slug"]
    assert "Free demo" in info["instructions"]
    paper = s.post(f"/api/v1/tests/{demo['slug']}/start").json()
    assert len(paper["questions"]) == 2
    result = s.post(f"/api/v1/attempts/{paper['attempt_id']}/submit", json={"answers": []}).json()
    assert result["full_test_slug"] == full["slug"]

    # After buying the pack the full test opens.
    pay(s, buy(s, pack["slug"]))
    assert s.post(f"/api/v1/tests/{full['slug']}/start").status_code == 200


def test_demo_questions_keep_the_full_tests_marks(bank, tick):
    tid, full, demo = _paid_test_with_demo(bank)
    detail = bank["client"].get(f"/api/v1/admin/tests/{demo['id']}").json()
    marks = [Decimal(q["marks"]) for s in detail["sections"] for q in s["questions"]]
    assert len(marks) == 2 and set(marks) <= {Decimal(1), Decimal(2)}  # the full test's marks (1, 2, 2)
    assert Decimal(demo["total_marks"]) == sum(marks)


def test_refresh_keeps_a_taken_demo_and_archiving_retires_it(bank, tick):
    c = bank["client"]
    tid, full, demo = _paid_test_with_demo(bank)
    again = c.post(f"/api/v1/admin/tests/{tid}/demo?size=1").json()
    assert again["id"] == demo["id"] and again["question_count"] == 1  # nobody took it yet: rebuilt
    s = student(bank, STUDENTS[1])
    s.post(f"/api/v1/tests/{demo['slug']}/start")
    kept = c.post(f"/api/v1/admin/tests/{tid}/demo?size=2").json()
    assert kept["question_count"] == 1  # taken: left as it was
    assert c.post(f"/api/v1/admin/tests/{demo['id']}/demo").status_code == 409  # a demo of a demo
    assert c.post(f"/api/v1/admin/tests/{tid}/status", json={"action": "archive"}).status_code == 200
    assert c.get(f"/api/v1/admin/tests/{demo['id']}").json()["status"] == "archived"
    assert TestClient(app).get("/api/v1/catalog/tests").json() == []


def test_small_tests_need_no_demo(bank, tick):
    c = bank["client"]
    tid = build_test(bank)
    publish(bank, tid)
    assert c.post(f"/api/v1/admin/tests/{tid}/demo?size=3").status_code == 422
    draft = build_test(bank, title="Draft")
    assert c.post(f"/api/v1/admin/tests/{draft}/demo").status_code == 409


def test_students_cannot_make_demos(bank):
    s = student(bank, STUDENTS[2])
    assert s.post("/api/v1/admin/tests/1/demo").status_code == 403



def test_one_free_test_per_section(bank, db, tick):
    """Per exam: the newest previous-year paper and the first full mock are free; the rest are paid."""
    from app.models import MockTest
    from app.models.enums import PublishStatus

    ids = {}
    for name, kind, year in [("old", "previous_year", 2021), ("new", "previous_year", 2023),
                             ("mock1", "full_length", None), ("mock2", "full_length", None)]:
        extra = {"pyq_year": year} if year else {}
        tid = build_test(bank, title=f"Test {name}", kind=kind, is_free=name in ("old", "mock2"), **extra)
        publish(bank, tid)
        ids[name] = tid
    db.expire_all()
    changed = demos.one_free_per_section(db)
    db.commit()
    free = {name for name, tid in ids.items() if db.get(MockTest, tid).is_free}
    assert free == {"new", "mock1"}
    assert len(changed) == 4
    assert demos.one_free_per_section(db) == []  # nothing left to change

    demo = demos.make_demo(db, db.get(MockTest, ids["mock2"]), size=1)
    db.commit()
    assert demo is not None and demos.retire_all_demos(db) == 1
    db.commit()
    assert db.get(MockTest, demo.id).status == PublishStatus.ARCHIVED
