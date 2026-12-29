from sqlalchemy import func, select

from app.models import Examination, ExamPattern, Question, Subject, Topic
from app.models.enums import QuestionType
from app.seed.data import SUBJECTS
from app.seed.run import seed, topic_code


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_lists_only_active_examinations(client):
    codes = [e["code"] for e in client.get("/api/v1/examinations").json()]
    assert codes == ["GATE_AG", "ICAR_PG", "CWC_MT_TECH", "ICAR_T3_T4", "NSC_DT_AE", "OICL_AO_AG", "BPSC_AE", "RPSC_AE", "UPPSC_AE",
                     "UPSSSC_JE_AG", "MPESB_G3_AE"]


def test_gate_detail_has_pattern_and_syllabus_tree(client):
    r = client.get("/api/v1/examinations/gate_ag")
    assert r.status_code == 200
    body = r.json()
    pattern = body["patterns"][0]
    assert pattern["duration_minutes"] == 180
    assert pattern["marking_scheme"]["rules"]["MCQ"]["negative_fraction"] == "1/3"
    assert pattern["is_verified"] is False
    subjects = {link["subject"]["code"]: link for link in body["subject_links"]}
    assert "RE" not in subjects
    hydro = next(t for t in subjects["SWCE"]["subject"]["topics"] if t["name"] == "Hydrology")
    assert "Runoff estimation" in [s["name"] for s in hydro["subtopics"]]
    assert body["category"] == {"code": "GENERAL", "name": "General examinations"}
    assert subjects["APE"]["subject"]["name"] == "Agricultural Process Engineering"
    docs = body["syllabus_documents"]
    assert docs == [{"year": 2026, "title": docs[0]["title"], "url": "/syllabus/GATE_AG_2026_Syllabus.pdf"}]


def test_unknown_or_inactive_exam_404(client):
    assert client.get("/api/v1/examinations/NOPE").status_code == 404
    assert client.get("/api/v1/examinations/UPSC_IES").status_code == 404


def test_seed_is_idempotent_and_keeps_verified_patterns(db):
    topics_before = db.scalar(select(func.count()).select_from(Topic))
    pattern = db.scalars(select(ExamPattern).join(Examination).where(Examination.code == "GATE_AG")).one()
    pattern.is_verified = True
    pattern.duration_minutes = 181
    db.commit()

    seed(db)
    db.commit()

    assert db.scalar(select(func.count()).select_from(Topic)) == topics_before
    db.refresh(pattern)
    assert pattern.duration_minutes == 181


def test_topic_codes_unique_and_fit_column():
    for _, _, topics, *_ in SUBJECTS:
        codes = [topic_code(t) for t, _ in topics] + [topic_code(t, st) for t, subs in topics for st in subs]
        assert len(codes) == len(set(codes))
        assert all(len(c) <= 60 for c in codes)


def test_seed_removes_outdated_topics_but_keeps_used_ones(db):
    subj = db.scalars(select(Subject).where(Subject.code == "SWCE")).one()
    unused = Topic(subject_id=subj.id, code="OLD_UNUSED", name="Old unused topic")
    used = Topic(subject_id=subj.id, code="OLD_USED", name="Old used topic")
    db.add_all([unused, used])
    db.flush()
    db.add(Question(code="AG-TEST-0001", type=QuestionType.NAT, stem="x", nat_answer_min=1, nat_answer_max=1,
                    subject_id=subj.id, topic_id=used.id))
    db.commit()

    seed(db)
    db.commit()

    codes = set(db.scalars(select(Topic.code).where(Topic.subject_id == subj.id)))
    assert "OLD_UNUSED" not in codes
    assert "OLD_USED" in codes


def test_exam_categories_group_general_and_state_exams(client):
    cats = client.get("/api/v1/exam-categories").json()
    grouped = {c["code"]: [e["code"] for e in c["examinations"]] for c in cats}
    assert list(grouped) == ["GENERAL", "STATE_AE"]
    assert grouped["GENERAL"] == ["GATE_AG", "ICAR_PG", "CWC_MT_TECH", "ICAR_T3_T4", "NSC_DT_AE", "OICL_AO_AG"]  # UPSC inactive, so hidden
    assert grouped["STATE_AE"] == ["BPSC_AE", "RPSC_AE", "UPPSC_AE", "UPSSSC_JE_AG", "MPESB_G3_AE"]


def test_exam_removed_from_seed_is_deactivated_not_deleted(db):
    db.add(Examination(code="STATE_AE", name="Old generic state exam", short_name="State AE"))
    db.commit()

    seed(db)
    db.commit()

    old = db.scalars(select(Examination).where(Examination.code == "STATE_AE")).one()
    assert old.is_active is False


def test_cwc_assistant_manager_technical(client):
    body = client.get("/api/v1/examinations/CWC_MT_TECH").json()
    assert body["category"]["code"] == "GENERAL"
    assert body["name"] == "CWC Assistant Manager (Technical)"
    pattern = body["patterns"][0]
    assert (pattern["duration_minutes"], pattern["total_questions"], float(pattern["total_marks"])) == (150, 200, 200)
    assert pattern["marking_scheme"]["rules"]["MCQ"]["negative_fraction"] == "1/4"
    sections = pattern["blueprint"]["sections"]
    assert [s["questions"] for s in sections] == [60, 40, 40, 30, 30]
    assert sum(s["duration_minutes"] for s in sections) == 150
    subjects = {link["subject"]["code"]: link["subject"] for link in body["subject_links"]}
    assert [t["name"] for t in subjects["CWC_PROF"]["topics"]] == [
        "Agricultural Process Engineering & Storage Systems", "Food Engineering & Preservation",
        "Food Chemistry & Nutrition", "Food Microbiology & Pest Control", "General Biology & Biotechnology",
        "Grain Storage, Quality Control & Chemical Preservation"]
    assert "ENTOMOLOGY" not in subjects and "FARM_MACHINERY" not in subjects
    assert body["syllabus_documents"][0]["url"] == "/syllabus/CWC_2024_Advertisement.pdf"


def test_uppsc_ae_prelims_and_mains(client):
    body = client.get("/api/v1/examinations/UPPSC_AE").json()
    papers = body["patterns"]
    assert [p["name"] for p in papers] == ["Prelims", "Mains Paper 1", "Mains Paper 2"]
    prelims, paper1, paper2 = papers
    assert (prelims["duration_minutes"], prelims["total_questions"], float(prelims["total_marks"])) == (120, 150, 300)
    assert prelims["blueprint"]["qualifying"] is True
    assert [s["questions"] for s in prelims["blueprint"]["sections"]] == [25, 25, 100]
    assert sum(s["marks"] for s in prelims["blueprint"]["sections"]) == 300
    for paper in (paper1, paper2):
        assert (paper["duration_minutes"], paper["total_questions"], float(paper["total_marks"])) == (150, 125, 375)
        assert paper["marking_scheme"]["rules"]["MCQ"]["negative_fraction"] == "1/3"
    assert all(p["is_verified"] is False for p in papers)
    subjects = {link["subject"]["code"]: link["subject"] for link in body["subject_links"]}
    assert list(subjects) == ["ENGG_APTITUDE", "GEN_HINDI", "UP_GK", "UP_GS"]
    assert "समास" in [t["name"] for t in subjects["GEN_HINDI"]["topics"]]
    assert len(subjects["ENGG_APTITUDE"]["topics"]) == 22


def test_non_latin_topic_names_get_distinct_codes():
    names = ["समास", "प्रत्यय", "उपसर्ग और प्रत्यय"]
    codes = [topic_code(n) for n in names]
    assert len(set(codes)) == 3 and all(codes)
    assert topic_code("Hydrology") == "HYDROLOGY"  # English codes unchanged


def test_subject_dropped_from_exam_is_unlinked(db):
    from app.models import ExaminationSubject

    exam = db.scalars(select(Examination).where(Examination.code == "UPPSC_AE")).one()
    farm = db.scalars(select(Subject).where(Subject.code == "FARM_MACHINERY")).one()
    db.add(ExaminationSubject(examination_id=exam.id, subject_id=farm.id))
    db.commit()

    seed(db)
    db.commit()
    db.refresh(exam)

    assert "FARM_MACHINERY" not in [link.subject.code for link in exam.subject_links]


def test_paper_renamed_in_seed_is_hidden(db, client):
    exam = db.scalars(select(Examination).where(Examination.code == "UPPSC_AE")).one()
    scheme = exam.patterns[0].marking_scheme_id
    db.add(ExamPattern(examination_id=exam.id, name="Old paper", effective_from_year=2024, duration_minutes=60,
                       marking_scheme_id=scheme, blueprint={}))
    db.commit()

    seed(db)
    db.commit()

    names = [p["name"] for p in client.get("/api/v1/examinations/UPPSC_AE").json()["patterns"]]
    assert "Old paper" not in names
    assert db.scalars(select(ExamPattern).where(ExamPattern.name == "Old paper")).one().is_active is False


def test_bpsc_two_papers_and_two_official_pdfs(client):
    body = client.get("/api/v1/examinations/BPSC_AE").json()
    subjects = {link["subject"]["code"]: link["subject"] for link in body["subject_links"]}
    assert list(subjects) == ["BR_AE_P1", "BR_AE_P2", "BR_HINDI", "BR_GK"]
    assert "Parshall" in str(subjects["BR_AE_P1"]["topics"])
    assert "Bond's" in str(subjects["BR_AE_P2"]["topics"])
    assert "दसवीं" in subjects["BR_HINDI"]["description"]
    # Taken from the 2023 question booklets (the syllabus PDFs give no pattern): unverified.
    papers = [(p["name"], p["total_questions"], float(p["total_marks"]), p["is_verified"]) for p in body["patterns"]]
    assert papers == [("Agricultural Engineering Paper 1", 100, 200.0, False),
                      ("Agricultural Engineering Paper 2", 100, 200.0, False)]
    urls = [d["url"] for d in body["syllabus_documents"]]
    assert urls == ["/syllabus/BPSC_Agri_Engg_Syllabus_2024.pdf", "/syllabus/BPSC_General_Hindi_GK_Syllabus_2024.pdf"]


def test_rpsc_assistant_agriculture_engineer(client):
    body = client.get("/api/v1/examinations/RPSC_AE").json()
    (paper,) = body["patterns"]
    assert (paper["duration_minutes"], paper["total_questions"], float(paper["total_marks"])) == (150, 150, 150)
    assert paper["is_verified"] is False
    subjects = [link["subject"]["code"] for link in body["subject_links"]]
    assert subjects == ["RJ_SURVEY", "RJ_SWC", "RJ_IDE", "RJ_FPM", "RJ_PROC", "RJ_ELEC_HOUSING", "RJ_RE",
                        "GEN_HINDI", "RJ_GS"]
    rj_gs = body["subject_links"][-1]["subject"]
    topic_names = [t["name"] for t in rj_gs["topics"]]
    assert "History, Culture and Geography of Rajasthan" in topic_names
    assert "Culture and Traditions of Uttar Pradesh" not in topic_names
    assert body["syllabus_documents"][0]["url"].endswith("RPSC_Assistant_Agriculture_Engineer_Syllabus.pdf")


def test_every_syllabus_pdf_exists():
    from pathlib import Path

    from app.seed.data import EXAMINATIONS

    public = Path(__file__).resolve().parents[2] / "frontend" / "public"
    for exam in EXAMINATIONS:
        for doc in exam.get("syllabus_documents", []):
            assert (public / doc["url"].lstrip("/")).is_file(), doc["url"]


def test_state_exams_list_hindi_and_gs_last(client):
    """Every state exam shows General Hindi / General Studies after its technical syllabus."""
    expected = {"BPSC_AE": {"BR_HINDI", "BR_GK"}, "RPSC_AE": {"GEN_HINDI", "RJ_GS"},
                "UPPSC_AE": {"GEN_HINDI", "UP_GK", "UP_GS"}}
    for code, general in expected.items():
        links = client.get(f"/api/v1/examinations/{code}").json()["subject_links"]
        flags = [link["is_general"] for link in links]
        assert flags == sorted(flags), code  # technical (False) first, general (True) last
        assert {link["subject"]["code"] for link in links if link["is_general"]} == general
