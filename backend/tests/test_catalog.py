from sqlalchemy import func, select

from app.models import Examination, ExamPattern, Topic
from app.seed.run import seed


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_lists_only_active_examinations(client):
    codes = [e["code"] for e in client.get("/api/v1/examinations").json()]
    assert codes == ["GATE_AG", "ICAR_PG", "BPSC_AE", "STATE_AE"]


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
