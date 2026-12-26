"""Free for the first students: every paid pack opens at login for the first N students, then the offer ends."""
from fastapi.testclient import TestClient

from app.main import app
from tests.test_commerce import buy, make_series, pay, shop, slug_of  # noqa: F401  (fixture)
from tests.test_mock_tests import STUDENTS, bank, student, tick  # noqa: F401  (fixtures)
from tests.test_questions import admin  # noqa: F401  (fixture)


def test_first_students_get_paid_packs_free_then_places_run_out(shop):
    shop["env"]["settings"].early_free_students = 2
    anon = TestClient(app)
    assert anon.get("/api/v1/early-offer").json() == {"total": 2, "left": 2}

    first = student(shop, STUDENTS[0])
    paid = slug_of(first, "Full mock 1")
    assert not paid["locked"]
    assert first.post(f"/api/v1/tests/{paid['slug']}/start").status_code == 200
    access = first.get(f"/api/v1/series/{shop['series']['slug']}").json()["access"]
    assert access["active"] and access["source"] == "free"
    assert anon.get("/api/v1/early-offer").json() == {"total": 2, "left": 1}

    student(shop, STUDENTS[1])
    assert anon.get("/api/v1/early-offer").json() is None  # all places taken

    third = student(shop, STUDENTS[2])
    assert slug_of(third, "Full mock 1")["locked"]
    assert third.post(f"/api/v1/tests/{paid['slug']}/start").status_code == 403


def test_a_student_with_a_place_gets_packs_added_later_and_bought_packs_stay(shop, db):
    from app.commerce import early
    from app.models import Entitlement
    shop["env"]["settings"].early_free_students = 1
    s = student(shop, STUDENTS[0])
    user = shop["env"]["store"].find(email=STUDENTS[0]["email"])
    later = make_series(shop, [], price=999, title="Later pack")
    assert early.give(db, user, 1) == [later["slug"]]  # their next login
    assert early.give(db, user, 1) == []  # nothing new
    rows = db.query(Entitlement).all()
    assert len(rows) == 2 and all(e.note == early.NOTE for e in rows)
    assert s.get("/api/v1/early-offer").json() is None


def test_bought_pack_is_left_as_it_is(shop, db):
    from app.commerce import early
    from app.models import Entitlement
    s = student(shop, STUDENTS[0])  # offer off: buys the pack
    pay(s, buy(s, shop["series"]["slug"]))
    shop["env"]["settings"].early_free_students = 50
    user = shop["env"]["store"].find(email=STUDENTS[0]["email"])
    assert early.give(db, user, 50) == []
    e = db.query(Entitlement).one()
    assert e.source.value == "purchase" and e.note != early.NOTE


def test_admins_take_no_place(shop, db):
    from app.commerce import early
    admin_user = next(u for u in shop["env"]["store"].all() if u.role == "admin")
    assert early.give(db, admin_user, 50) == []


def test_a_logged_in_student_can_claim_a_place(shop):
    s = student(shop, STUDENTS[0])  # logged in while the offer was off
    assert slug_of(s, "Full mock 1")["locked"]
    shop["env"]["settings"].early_free_students = 50
    assert s.post("/api/v1/early-offer/claim").json() == [shop["series"]["slug"]]
    assert not slug_of(s, "Full mock 1")["locked"]
    assert TestClient(app).post("/api/v1/early-offer/claim").status_code == 401
