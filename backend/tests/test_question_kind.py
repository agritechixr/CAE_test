"""Theory vs numerical questions: detection, override, filter, import and the test mix."""
import pytest

from app.questions.nature import looks_numerical
from tests.test_mock_tests import publish_question
from tests.test_questions import admin, create  # noqa: F401  (fixture)


@pytest.mark.parametrize("qtype, stem, options, expected", [
    ("NAT", "Runoff depth?", [], True),
    ("MCQ", "A crop needs 4 cm of water and 5 cm is applied. The application efficiency is",
     ["60%", "70%", "80%", "90%"], True),
    ("MCQ", "A reaper with a 1.6 m cutter bar works at 2 km/h with 80% field efficiency. Its field capacity is",
     ["0.256 ha/h", "0.156 ha/h", "0.356 ha/h", "0.456 ha/h"], True),
    ("MCQ", "The eigenvalues of $\\begin{bmatrix} 6 & 1 \\\\ -2 & 3 \\end{bmatrix}$ are",
     ["(3, 6)", "(1, -2)", "(5, 4)", "(1, 6)"], True),
    ("MCQ", "A thresher gives 170 kg/h at 14% moisture and B 190 kg/h. The better one and its output are",
     ["0.35 and 7373", "0.93 and 3733", "0.35 and 3733", "0.93 and 7373"], True),
    # recall: one number, or no data at all
    ("MCQ", "Wind of Beaufort number 6 has a speed of", ["3.6-5 m/s", "11-14 m/s", "17-21 m/s", "25 m/s"], False),
    ("MCQ", "The temperature of an oxy-acetylene flame is about", ["2800 °C", "3000 °C", "3200 °C", "3450 °C"], False),
    ("MCQ", "Which implement is used for primary tillage?", ["Plough", "Seed drill", "Sprayer", "Thresher"], False),
    # numbered statements and match codes are choices, not values
    ("MCQ", "Consider statements 1, 2 and 3 about pumps. Which are correct?",
     ["1 only", "1 and 2 only", "2 and 3 only", "1, 2 and 3"], False),
    ("MCQ", "Match List 1 (4 items) with List 2 (4 items)", ["P-3, Q-2, R-1, S-4", "P-2, Q-3, R-4, S-1",
                                                           "P-1, Q-2, R-3, S-4", "P-4, Q-1, R-2, S-3"], False),
])
def test_detection(qtype, stem, options, expected):
    assert looks_numerical(qtype, stem, options) is expected


def test_editor_detects_and_admin_can_override(admin):
    c = admin["client"]
    theory = create(admin)
    assert theory["is_numerical"] is False
    calc = create(admin, stem="A plough of 1.2 m width works at 4 km/h. Its theoretical field capacity is",
                  options=[{"content": "0.48 ha/h", "is_correct": True}, {"content": "0.24 ha/h"},
                           {"content": "0.96 ha/h"}, {"content": "4.8 ha/h"}])
    assert calc["is_numerical"] is True
    forced = create(admin, stem="A recall question quoting 2 numbers: 540 and 1000 rpm PTO speeds are for",
                    is_numerical=False)
    assert forced["is_numerical"] is False
    nat = create(admin, type="NAT", options=[], nat_answer_min="1", nat_answer_max="2", is_numerical=False)
    assert nat["is_numerical"] is True  # NAT is always numerical
    numerical = c.get("/api/v1/admin/questions", params={"numerical": "true"}).json()
    assert {q["code"] for q in numerical["items"]} == {calc["code"], nat["code"]}
    assert c.get("/api/v1/admin/questions", params={"numerical": "false"}).json()["total"] == 2


def test_import_kind_column(admin):
    c = admin["client"]
    csv = ("type,subject,topic,kind,stem,option_a,option_b,correct,exams\n"
           "MCQ,FARM_MACHINERY,Farm Machinery,numerical,Which is right?,A,B,A,GATE_AG\n"
           "MCQ,FARM_MACHINERY,Farm Machinery,,Which tool tills?,Plough,Drill,A,GATE_AG\n"
           "MCQ,FARM_MACHINERY,Farm Machinery,maybe,Which one?,A,B,A,GATE_AG\n")
    r = c.post("/api/v1/admin/questions-import?dry_run=true", files={"file": ("q.csv", csv.encode(), "text/csv")})
    body = r.json()
    assert any("kind must be theory or numerical" in str(e) for e in body.get("errors", body.get("rows", [])))


@pytest.fixture()
def mixed_bank(admin):
    """10 theory and 10 numerical published GATE AG questions in Farm Machinery."""
    for i in range(10):
        publish_question(admin, stem=f"Theory question number {i}: which implement?", is_numerical=False)
        publish_question(admin, stem=f"Numerical question {i}: compute the field capacity", is_numerical=True)
    return admin


def gen(a, **body):
    r = a["client"].post("/api/v1/admin/tests/generate", json={
        "exam_code": "GATE_AG", "kind": "subject_wise", "subject_code": "FARM_MACHINERY", "seed": 5, **body})
    assert r.status_code == 201, r.text
    return r.json()


def kinds(test):
    qs = [q for s in test["sections"] for q in s["questions"]]
    return sum(q["is_numerical"] for q in qs), sum(not q["is_numerical"] for q in qs)


def test_generator_keeps_the_numerical_share(mixed_bank):
    assert kinds(gen(mixed_bank, question_count=10, numerical_percent=20)) == (2, 8)
    assert kinds(gen(mixed_bank, question_count=10, numerical_percent=0)) == (0, 10)
    # Pattern share (GATE technical section: 80%) applies to subject tests too, unless turned off.
    assert kinds(gen(mixed_bank, question_count=10)) == (8, 2)
    assert sum(kinds(gen(mixed_bank, question_count=10, use_pattern_mix=False))) == 10
    # Not enough theory: numerical questions fill the gap, with a warning giving the real mix.
    short = gen(mixed_bank, question_count=15, numerical_percent=10)
    assert kinds(short) == (5, 10)
    assert any("5 numerical and 10 theory questions (33% numerical); the target was 10%" in w
               for w in short["warnings"])
