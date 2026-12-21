"""Hindi medium: a question's Hindi version reaches the exam screen and the review; English stays the reference."""
from app.questions import hindi_loader
from tests.test_mock_tests import STUDENTS, answers, bank, build_test, publish, student, tick  # noqa: F401  (fixtures)
from tests.test_questions import act, admin, mcq  # noqa: F401  (fixture)

HI = {"stem": "प्राथमिक जुताई के लिए किस उपकरण का प्रयोग होता है?",
      "options": ["मोल्ड बोर्ड हल", "सीड ड्रिल", "स्प्रेयर", "थ्रेशर"], "solution": "मोल्ड बोर्ड हल मिट्टी को काटकर पलटता है।"}


def test_hindi_version_reaches_the_test_screen_and_review(bank, db, tick, monkeypatch):
    from app.mocktests import engine
    monkeypatch.setattr(engine, "HINDI_MEDIUM", {"GATE_AG"})  # the test bank is GATE AG; treat it as Hindi medium
    full = publish(bank, build_test(bank))  # published before the translation: its frozen copy gets it too
    code = bank["mcq"]["code"]
    result = hindi_loader.load(db, {code: HI, "NO-SUCH-Q": HI, bank["msq"]["code"]: {**HI, "options": ["एक"]}})
    db.commit()
    assert result["saved"] == 1 and result["test_copies"] >= 1
    assert result["unknown"] == ["NO-SUCH-Q"] and "Hindi options" in result["rejected"][bank["msq"]["code"]]

    s = student(bank, STUDENTS[0])
    paper = s.post(f"/api/v1/tests/{full['slug']}/start").json()
    assert paper["hindi_questions"] == 1
    mcq_q = next(q for q in paper["questions"] if q["type"] == "MCQ")
    assert mcq_q["hi"] == {"stem": HI["stem"], "options": HI["options"], "solution": None}  # no solution mid-test
    assert mcq_q["stem"].startswith("Which implement")  # English unchanged
    assert all(q["hi"] is None for q in paper["questions"] if q["type"] != "MCQ")

    s.post(f"/api/v1/attempts/{paper['attempt_id']}/submit", json=answers(paper, mcq=[0]))
    review = s.get(f"/api/v1/attempts/{paper['attempt_id']}/result").json()["questions"]
    hi = next(q for q in review if q["type"] == "MCQ")["hi"]
    assert hi["stem"] == HI["stem"] and hi["solution"] == HI["solution"]


def test_no_hindi_in_english_only_exams_or_tests_without_it(bank, db, tick):
    full = publish(bank, build_test(bank))
    paper = student(bank, STUDENTS[1]).post(f"/api/v1/tests/{full['slug']}/start").json()
    assert paper["hindi_questions"] == 0
    # GATE AG is English only: a translated question shared with it stays English there.
    hindi_loader.load(db, {bank["mcq"]["code"]: HI})
    db.commit()
    paper = student(bank, STUDENTS[2]).post(f"/api/v1/tests/{full['slug']}/start").json()
    assert paper["hindi_questions"] == 0 and all(q["hi"] is None for q in paper["questions"])
