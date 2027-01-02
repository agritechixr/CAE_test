"""Weeks 4–6: building and publishing tests, taking them, marking, results and analytics."""
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.core import clock
from app.main import app
from tests.test_questions import admin, act, create  # noqa: F401  (fixture)
from tests.test_student_portal import signup_and_login

STUDENTS = [
    {"name": "Ravi Kumar", "email": "ravi@example.com", "phone": "+91 91111 11111", "password": "secret123"},
    {"name": "Meena Devi", "email": "meena@example.com", "phone": "+91 92222 22222", "password": "secret123"},
    {"name": "Arjun Singh", "email": "arjun@example.com", "phone": "+91 93333 33333", "password": "secret123"},
]


class Clock:
    def __init__(self):
        self.now = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)

    def __call__(self):
        return self.now

    def advance(self, **kw):
        self.now += timedelta(**kw)


@pytest.fixture()
def tick(monkeypatch):
    c = Clock()
    monkeypatch.setattr(clock, "now", c)
    return c


@pytest.fixture()
def present(monkeypatch):
    """The student stays on the test page: the clock jumps in these tests stand for a page that keeps saving."""
    from app.mocktests import engine
    monkeypatch.setattr(engine, "AWAY_SECONDS", 10**7)


def student(admin, data):
    """A separate browser (cookie jar) logged in as a new student."""
    env = dict(admin["env"], client=TestClient(app))
    signup_and_login(env, data)
    return env["client"]


def publish_question(a, **changes):
    q = create(a, **changes)
    assert act(a, q["public_id"], "submit").status_code == 200
    r = act(a, q["public_id"], "publish")
    assert r.status_code == 200, r.text
    return q


@pytest.fixture()
def bank(admin, db):
    """Three published GATE AG questions: an MCQ (A correct), an MSQ (A, C) and a NAT (2.4 to 2.6)."""
    mcq = publish_question(admin)
    msq = publish_question(admin, type="MSQ", stem="Which are primary tillage implements?",
                           options=[{"content": "Mould board plough", "is_correct": True}, {"content": "Seed drill"},
                                    {"content": "Disc plough", "is_correct": True}, {"content": "Sprayer"}],
                           default_marks="2")
    nat = publish_question(admin, type="NAT", stem="Draft (kN) of the plough?", options=[],
                           nat_answer_min="2.4", nat_answer_max="2.6", nat_unit="kN", default_marks="2")
    return {**admin, "mcq": mcq, "msq": msq, "nat": nat}


def build_test(bank, scheme="GATE", **details):
    c = bank["client"]
    body = {"title": "Farm machinery practice", "exam_code": "GATE_AG", "kind": "full_length",
            "duration_minutes": 30, "is_free": True}
    body.update(details)
    t = c.post("/api/v1/admin/tests", json=body)
    assert t.status_code == 201, t.text
    tid = t.json()["id"]
    r = c.put(f"/api/v1/admin/tests/{tid}/sections", json={"sections": [
        {"name": "Technical", "marking_scheme_code": scheme, "questions": [
            {"question_id": bank["mcq"]["public_id"], "marks": "1"},
            {"question_id": bank["msq"]["public_id"], "marks": "2"},
            {"question_id": bank["nat"]["public_id"], "marks": "2"}]}]})
    assert r.status_code == 200, r.text
    return tid


def publish(bank, tid):
    r = bank["client"].post(f"/api/v1/admin/tests/{tid}/status", json={"action": "publish"})
    assert r.status_code == 200, r.text
    return r.json()


def answers(paper, seq=1, mcq=None, msq=None, nat=None, **flags):
    by_type = {q["type"]: q["id"] for q in paper["questions"]}
    out = []
    if mcq is not None:
        out.append({"question_id": by_type["MCQ"], "selected": mcq, "seq": seq, "time_spent_seconds": 30, **flags})
    if msq is not None:
        out.append({"question_id": by_type["MSQ"], "selected": msq, "seq": seq, "time_spent_seconds": 60})
    if nat is not None:
        out.append({"question_id": by_type["NAT"], "nat_value": nat, "seq": seq, "time_spent_seconds": 90})
    return {"answers": out}


def take(client, slug, **kw):
    paper = client.post(f"/api/v1/tests/{slug}/start").json()
    r = client.post(f"/api/v1/attempts/{paper['attempt_id']}/submit", json=answers(paper, **kw))
    assert r.status_code == 200, r.text
    return r.json()


# ---------------- admin ----------------

def test_students_cannot_manage_tests(env):
    signup_and_login(env)
    assert env["client"].get("/api/v1/admin/tests").status_code == 403


def test_build_publish_and_freeze(bank, tick):
    c = bank["client"]
    tid = build_test(bank)
    t = c.get(f"/api/v1/admin/tests/{tid}").json()
    assert t["status"] == "draft" and t["question_count"] == 3 and Decimal(t["total_marks"]) == 5
    t = publish(bank, tid)
    assert t["status"] == "published" and t["published_at"]
    # A published test's paper is fixed.
    assert c.put(f"/api/v1/admin/tests/{tid}/sections", json={"sections": [
        {"name": "X", "marking_scheme_code": "GATE", "questions": []}]}).status_code == 409
    # Editing the question in the bank does not change the published test.
    q = c.get(f"/api/v1/admin/questions/{bank['mcq']['public_id']}").json()
    body = {k: q[k] for k in ("type", "difficulty", "subject_id", "topic_id", "exam_codes", "source", "solution")}
    body.update(stem="Changed wording?", options=[{"content": "X", "is_correct": True}, {"content": "Y"}])
    assert c.put(f"/api/v1/admin/questions/{q['public_id']}", json=body).status_code == 200
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    mcq = next(x for x in paper["questions"] if x["type"] == "MCQ")
    assert mcq["stem"] == "Which implement is used for primary tillage?" and len(mcq["options"]) == 4


def test_publish_needs_published_questions(bank):
    c = bank["client"]
    draft = create(bank, stem="An unpublished question?")
    t = c.post("/api/v1/admin/tests", json={"title": "Draft check", "exam_code": "GATE_AG", "duration_minutes": 10}).json()
    r = c.put(f"/api/v1/admin/tests/{t['id']}/sections", json={"sections": [
        {"name": "A", "marking_scheme_code": "GATE", "questions": [{"question_id": draft["public_id"], "marks": 1}]}]})
    assert r.status_code == 200 and r.json()["warnings"]
    r = c.post(f"/api/v1/admin/tests/{t['id']}/status", json={"action": "publish"})
    assert r.status_code == 422 and draft["code"] in r.text


def test_generate_subject_and_full_length_tests(bank):
    c = bank["client"]
    r = c.post("/api/v1/admin/tests/generate", json={"exam_code": "GATE_AG", "kind": "subject_wise",
                                                     "subject_code": "FARM_MACHINERY", "question_count": 10, "seed": 1})
    assert r.status_code == 201, r.text
    t = r.json()
    assert t["question_count"] == 3 and any("Only 3 of 10" in w for w in t["warnings"])
    assert t["sections"][0]["marking_scheme_code"] == "GATE"
    full = c.post("/api/v1/admin/tests/generate", json={"exam_code": "GATE_AG", "kind": "full_length"}).json()
    # No General Aptitude questions yet: that section is left out, with a warning.
    assert [s["name"] for s in full["sections"]] == ["Agricultural Engineering"]
    assert full["duration_minutes"] == 180 and any("Left out empty section(s): General Aptitude" in w for w in full["warnings"])
    assert any("the pattern says 100." in w for w in full["warnings"])
    assert c.post("/api/v1/admin/tests/generate", json={"exam_code": "ICAR_PG", "kind": "subject_wise",
                                                        "subject_code": "SWCE"}).status_code == 422


def test_generate_previous_year_paper_in_question_order(admin):
    for n in (3, 1, 2):
        publish_question(admin, stem=f"PYQ number {n}?", source="previous_year", pyq_exam_code="GATE_AG",
                         pyq_year=2023, pyq_reference=f"Q.{n}")
    t = admin["client"].post("/api/v1/admin/tests/generate",
                             json={"exam_code": "GATE_AG", "kind": "previous_year", "pyq_year": 2023}).json()
    assert [q["stem"] for q in t["sections"][0]["questions"]] == ["PYQ number 1?", "PYQ number 2?", "PYQ number 3?"]
    assert t["title"] == "GATE AG 2023 previous-year paper"


def test_unpublish_only_before_attempts_and_delete_drafts(bank, tick):
    c = bank["client"]
    tid = build_test(bank)
    t = publish(bank, tid)
    assert c.post(f"/api/v1/admin/tests/{tid}/status", json={"action": "unpublish"}).status_code == 200
    t = publish(bank, tid)
    take(student(bank, STUDENTS[0]), t["slug"], mcq=[0])
    assert c.post(f"/api/v1/admin/tests/{tid}/status", json={"action": "unpublish"}).status_code == 409
    assert c.delete(f"/api/v1/admin/tests/{tid}").status_code == 409
    assert c.post(f"/api/v1/admin/tests/{tid}/status", json={"action": "archive"}).status_code == 200
    draft = build_test(bank, title="Throwaway")
    assert c.delete(f"/api/v1/admin/tests/{draft}").status_code == 204


# ---------------- taking a test ----------------

def test_paper_never_contains_answers(bank, tick):
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    assert [x["slug"] for x in s.get("/api/v1/tests", params={"exam": "GATE_AG"}).json()] == [t["slug"]]
    info = s.get(f"/api/v1/tests/{t['slug']}").json()
    assert "1/3" not in str(info) and "0.33" in info["marking"][0]["text"]
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    text = str(paper)
    assert "is_correct" not in text and "2.4" not in text and "solution" not in text
    mcq = next(x for x in paper["questions"] if x["type"] == "MCQ")
    assert Decimal(mcq["negative_marks"]) == Decimal("0.33")
    # Starting again resumes the same attempt.
    assert s.post(f"/api/v1/tests/{t['slug']}/start").json()["attempt_id"] == paper["attempt_id"]


def test_marking_with_negative_and_partial(bank, tick):
    t = publish(bank, build_test(bank))
    r = take(student(bank, STUDENTS[0]), t["slug"], mcq=[1], msq=[0, 2], nat="2.5")
    # wrong MCQ -1/3, right MSQ +2, right NAT +2
    assert Decimal(r["score"]) == Decimal("3.6667") and Decimal(r["max_score"]) == 5
    assert (r["correct"], r["incorrect"], r["unanswered"]) == (2, 1, 0)
    tid2 = build_test(bank, title="Partial", scheme="NO_NEGATIVE")
    c = bank["client"]
    c.post(f"/api/v1/admin/tests/{tid2}/status", json={"action": "publish"})
    slug2 = c.get(f"/api/v1/admin/tests/{tid2}").json()["slug"]
    r = take(student(bank, STUDENTS[1]), slug2, mcq=[0], msq=[0], nat="9")
    assert Decimal(r["score"]) == 1 and r["partial"] == 0 and r["incorrect"] == 2  # no partial in NO_NEGATIVE


def test_autosave_ignores_stale_saves_and_validates(bank, tick):
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    url = f"/api/v1/attempts/{paper['attempt_id']}/answers"
    assert s.put(url, json=answers(paper, seq=5, mcq=[2], marked_for_review=True)).json()["saved"] == 1
    late = s.put(url, json=answers(paper, seq=3, mcq=[0])).json()
    assert late["saved"] == 0 and late["ignored"] == 1
    saved = s.get(f"/api/v1/attempts/{paper['attempt_id']}").json()["responses"]
    assert saved[0]["selected"] == [2] and saved[0]["marked_for_review"] is True and saved[0]["seq"] == 5
    assert s.put(url, json=answers(paper, seq=9, mcq=[0, 1])).status_code == 422
    assert s.put(url, json=answers(paper, seq=9, mcq=[7])).status_code == 422
    assert s.put(url, json=answers(paper, seq=9, nat="abc")).status_code == 422
    # Another student cannot see or change this attempt.
    other = student(bank, STUDENTS[1])
    assert other.get(f"/api/v1/attempts/{paper['attempt_id']}").status_code == 404
    assert other.put(url, json=answers(paper, seq=10, mcq=[0])).status_code == 404


def test_time_is_server_side_and_expired_tests_submit_themselves(bank, tick, present):
    t = publish(bank, build_test(bank))  # 30 minutes
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    url = f"/api/v1/attempts/{paper['attempt_id']}/answers"
    s.put(url, json=answers(paper, seq=1, mcq=[0]))
    tick.advance(minutes=30, seconds=30)  # inside the grace period: still saved
    assert s.put(url, json=answers(paper, seq=2, nat="2.5")).status_code == 200
    tick.advance(minutes=2)
    r = s.put(url, json=answers(paper, seq=3, msq=[0, 2]))
    assert r.status_code == 409 and "Time is up" in r.json()["detail"]
    result = s.get(f"/api/v1/attempts/{paper['attempt_id']}/result").json()
    assert result["status"] == "auto_submitted" and Decimal(result["score"]) == 3  # MCQ 1 + NAT 2, MSQ not saved
    assert result["time_taken_seconds"] == 30 * 60  # submitted at the deadline
    # Time spent on a question can never exceed the time since starting.
    assert all(q["time_spent_seconds"] <= 31 * 60 for q in result["questions"])


def test_abandoned_attempts_are_submitted_when_anyone_looks(bank, tick, present):
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    s.put(f"/api/v1/attempts/{paper['attempt_id']}/answers", json=answers(paper, mcq=[0]))
    tick.advance(minutes=29)
    s.put(f"/api/v1/attempts/{paper['attempt_id']}/answers", json=answers(paper, seq=2, mcq=[0]))  # there to the end
    tick.advance(hours=2)
    card = s.get("/api/v1/tests").json()  # Ravi has no chosen exams: all tests are listed
    assert card[0]["in_progress_attempt"] is None and card[0]["attempts"] == 1
    # Starting again makes a second attempt.
    again = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    assert again["attempt_id"] != paper["attempt_id"] and again["status"] == "in_progress"


def test_double_submit_is_harmless(bank, tick):
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{t['slug']}/start").json()
    url = f"/api/v1/attempts/{paper['attempt_id']}/submit"
    first = s.post(url, json=answers(paper, mcq=[0])).json()
    second = s.post(url, json=answers(paper, seq=2, mcq=[1])).json()
    assert first["score"] == second["score"] and Decimal(second["score"]) == 1
    assert s.put(f"/api/v1/attempts/{paper['attempt_id']}/answers",
                 json=answers(paper, seq=3, mcq=[1])).status_code == 409


def test_tests_open_at_release_time(bank, tick):
    t = publish(bank, build_test(bank, release_at=(tick.now + timedelta(days=1)).isoformat()))
    s = student(bank, STUDENTS[0])
    assert s.get("/api/v1/tests").json() == []
    assert s.post(f"/api/v1/tests/{t['slug']}/start").status_code == 404
    tick.advance(days=1, seconds=1)
    assert s.post(f"/api/v1/tests/{t['slug']}/start").status_code == 200


def test_public_catalog_lists_open_tests_without_sign_in(bank, tick):
    pyq = publish(bank, build_test(bank, title="GATE AG 2020 paper", kind="previous_year", pyq_year=2020))
    later = publish(bank, build_test(bank, title="Next week", release_at=(tick.now + timedelta(days=7)).isoformat()))
    build_test(bank, title="Still a draft")
    anon = TestClient(app)
    cards = anon.get("/api/v1/catalog/tests").json()
    assert [c["slug"] for c in cards] == [pyq["slug"]]
    card = cards[0]
    assert card["kind"] == "previous_year" and card["pyq_year"] == 2020 and card["exam_code"] == "GATE_AG"
    assert card["question_count"] == 3 and Decimal(card["total_marks"]) == 5
    assert "questions" not in card and "sections" not in card
    assert anon.get("/api/v1/catalog/tests?exam=BPSC_AE").json() == []
    tick.advance(days=8)
    assert {c["slug"] for c in anon.get("/api/v1/catalog/tests?exam=gate_ag").json()} == {pyq["slug"], later["slug"]}
    assert anon.post(f"/api/v1/tests/{pyq['slug']}/start").status_code == 401


# ---------------- results and analytics ----------------

def test_results_wait_for_the_answer_key_release(bank, tick):
    t = publish(bank, build_test(bank, answer_key_release_at=(tick.now + timedelta(hours=5)).isoformat()))
    s = student(bank, STUDENTS[0])
    r = take(s, t["slug"], mcq=[0])
    assert r["released"] is False and r["score"] is None and r["questions"] == []
    perf = s.get("/api/v1/me/performance").json()
    assert perf["attempts"][0]["score"] is None
    tick.advance(hours=5)
    r = s.get(f"/api/v1/attempts/{r['attempt_id']}/result").json()
    assert r["released"] and Decimal(r["score"]) == 1 and r["questions"][0]["solution"]


def test_result_analysis_rank_and_percentile(bank, tick):
    t = publish(bank, build_test(bank))
    ravi, meena, arjun = (student(bank, d) for d in STUDENTS)
    top = take(ravi, t["slug"], mcq=[0], msq=[0, 2], nat="2.5")    # 5
    mid = take(meena, t["slug"], mcq=[0], msq=[0])                  # 1 (MSQ wrong, no negative)
    low = take(arjun, t["slug"], mcq=[1])                           # -0.3333
    top = ravi.get(f"/api/v1/attempts/{top['attempt_id']}/result").json()
    mid = meena.get(f"/api/v1/attempts/{mid['attempt_id']}/result").json()

    assert top["comparison"]["rank"] == 1 and top["comparison"]["percentile"] == 100.0
    assert mid["comparison"]["rank"] == 2 and mid["comparison"]["percentile"] == 50.0
    assert low["comparison"]["rank"] == 3 and low["comparison"]["percentile"] == 0.0
    assert mid["comparison"]["candidates"] == 3 and Decimal(mid["comparison"]["topper_score"]) == 5
    assert sum(b["count"] for b in mid["comparison"]["score_distribution"]) == 3

    assert mid["accuracy"] == 50.0 and mid["unanswered"] == 1
    subject = mid["subjects"][0]
    assert subject["name"] == "Farm Machinery and Power" or subject["questions"] == 3
    assert subject["level"] in ("weak", "average", "strong")
    assert top["strong_subjects"] and low["weak_subjects"]
    assert {s["name"] for s in mid["sections"]} == {"Technical"}
    q1 = mid["questions"][0]
    assert q1["outcome"] == "correct" and q1["correct_positions"] == [0] and q1["time_spent_seconds"] == 30
    assert q1["correct_rate"] == pytest.approx(66.7) and q1["average_time_seconds"] == 30

    # Leaderboard: top students by score, first name and initial only; the student's own row is marked.
    board = mid["leaderboard"]
    assert [(r["rank"], r["name"]) for r in board] == [(1, "Ravi K."), (2, "Meena D."), (3, "Arjun S.")]
    assert [r["me"] for r in board] == [False, True, False] and Decimal(board[0]["score"]) == 5
    # Weak topics: the low scorer is pointed to the exam's chapter tests on that topic.
    chapter = publish(bank, build_test(bank, title="Chapter practice", kind="topic_wise",
                                       subject_code=bank["subject"].code, topic_id=bank["topic"].id))
    low = arjun.get(f"/api/v1/attempts/{low['attempt_id']}/result").json()
    assert top["practice"] == []  # nothing below 50 %
    weak = low["practice"][0]
    assert weak["missed"] == 3 and weak["score_percent"] < 50
    assert weak["tests"] == [{"slug": chapter["slug"], "title": "Chapter practice", "questions_on_topic": 3,
                              "done": False}]

    # A second attempt is practice: shown with its would-be rank, not counted.
    again = take(arjun, t["slug"], mcq=[0], msq=[0, 2], nat="2.5")
    assert again["attempt_number"] == 2 and again["comparison"]["counted_in_ranking"] is False
    assert again["comparison"]["candidates"] == 3 and again["comparison"]["rank"] == 1
    assert len(again["previous_attempts"]) == 2


def test_performance_history(bank, tick):
    t = publish(bank, build_test(bank))
    s = student(bank, STUDENTS[0])
    take(s, t["slug"], mcq=[1])
    tick.advance(hours=1)
    take(s, t["slug"], mcq=[0], msq=[0, 2], nat="2.5")
    perf = s.get("/api/v1/me/performance").json()
    assert perf["tests_taken"] == 2 and perf["best_percentage"] == 100.0
    assert [a["attempt_number"] for a in perf["attempts"]] == [2, 1]  # newest first
    assert perf["subjects"][0]["questions"] == 6 and perf["subjects"][0]["correct"] == 3


# ---------------- whole-bank generation, matched by syllabus ----------------

def _topic(db, subject_code, name, parent=None):
    from sqlalchemy import select

    from app.models import Subject, Topic
    subject = db.scalars(select(Subject).where(Subject.code == subject_code)).one()
    query = select(Topic).where(Topic.subject_id == subject.id, Topic.name == name)
    if parent is not None:
        query = query.where(Topic.parent_id == _topic(db, subject_code, parent)[1].id)
    return subject, db.scalars(query).one()


def _in(a, subject_code, topic, parent=None, **changes):
    subject, t = _topic(a["db"], subject_code, topic, parent)
    return publish_question(a, subject_id=subject.id, topic_id=t.id, **changes)


@pytest.fixture()
def crossbank(admin):
    """GATE hydrology/pump questions, a BPSC hydrology question and a BPSC workshop question."""
    a = admin
    return {**a,
            "gate_hydro": _in(a, "SWCE", "Analysis of precipitation data", "Hydrology", stem="Rain gauge density?"),
            "gate_nat": _in(a, "SWCE", "Hydrology", type="NAT", stem="Runoff depth (mm)?", options=[],
                            nat_answer_min="10", nat_answer_max="12"),
            "gate_pump": _in(a, "IDE", "Pump characteristics", "Wells and Pumps", stem="Specific speed?"),
            "bpsc_hydro": _in(a, "BR_AE_P1", "Hydrology", stem="Isohyetal method?", exam_codes=["BPSC_AE"]),
            "bpsc_workshop": _in(a, "BR_AE_P2", "Workshop Technology", stem="Arc welding?", exam_codes=["BPSC_AE"])}


def stems(test):
    return {q["stem"] for s in test["sections"] for q in s["questions"]}


def test_generate_from_the_whole_bank_by_syllabus(crossbank):
    c = crossbank["client"]
    gen = lambda **body: c.post("/api/v1/admin/tests/generate", json={"seed": 3, **body})  # noqa: E731
    _, hydro = _topic(crossbank["db"], "BR_AE_P1", "Hydrology")
    r = gen(exam_code="BPSC_AE", kind="topic_wise", topic_id=hydro.id, question_count=10)
    assert r.status_code == 201, r.text
    t = r.json()
    # GATE's hydrology MCQ comes in through the crosswalk; its NAT does not (BPSC papers are MCQ only).
    assert stems(t) == {"Rain gauge density?", "Isohyetal method?"}
    assert any("1 question(s) come from other exams' banks" in w for w in t["warnings"])
    assert gen(exam_code="BPSC_AE", kind="topic_wise", topic_id=hydro.id, whole_bank=False).json()["question_count"] == 1

    # Pumps sit under BPSC's "Hydraulic Machines and Soil Mechanics", not under its Hydrology.
    _, machines = _topic(crossbank["db"], "BR_AE_P1", "Hydraulic Machines and Soil Mechanics")
    assert stems(gen(exam_code="BPSC_AE", kind="topic_wise", topic_id=machines.id).json()) == {"Specific speed?"}

    # The other way: BPSC hydrology counts for GATE SWCE; BPSC workshop practice has no GATE counterpart.
    swce = gen(exam_code="GATE_AG", kind="subject_wise", subject_code="SWCE").json()
    assert stems(swce) == {"Rain gauge density?", "Runoff depth (mm)?", "Isohyetal method?"}
    full = gen(exam_code="GATE_AG", kind="full_length").json()
    assert "Arc welding?" not in stems(full) and "Isohyetal method?" in stems(full)
    only_nat = gen(exam_code="GATE_AG", kind="subject_wise", subject_code="SWCE", question_types=["NAT"]).json()
    assert stems(only_nat) == {"Runoff depth (mm)?"}

    # A full BPSC paper uses its new pattern: 2 marks each, no negative marking.
    paper = gen(exam_code="BPSC_AE", kind="full_length").json()
    assert {q["stem"] for q in paper["sections"][0]["questions"]} >= {"Rain gauge density?", "Isohyetal method?"}
    assert paper["sections"][0]["marking_scheme_code"] == "NO_NEGATIVE"
    assert all(Decimal(q["marks"]) == 2 for s in paper["sections"] for q in s["questions"])


def test_generate_avoids_questions_already_in_a_series(crossbank):
    c = crossbank["client"]
    first = c.post("/api/v1/admin/tests/generate", json={"exam_code": "GATE_AG", "kind": "subject_wise",
                                                         "subject_code": "SWCE", "question_count": 2, "seed": 1}).json()
    r = c.post("/api/v1/admin/series", json={"title": "SWCE series", "exam_code": "GATE_AG", "price_rupees": 499,
                                             "validity_days": 30, "items": [{"test_id": first["id"]}]})
    assert r.status_code == 201, r.text
    second = c.post("/api/v1/admin/tests/generate", json={"exam_code": "GATE_AG", "kind": "subject_wise",
                                                          "subject_code": "SWCE", "seed": 1,
                                                          "avoid_series_id": r.json()["id"]}).json()
    assert len(stems(second)) == 1 and not stems(second) & stems(first)
    assert c.post("/api/v1/admin/tests/generate", json={"exam_code": "GATE_AG", "kind": "subject_wise",
                                                        "subject_code": "SWCE", "avoid_series_id": 99999}).status_code == 422
