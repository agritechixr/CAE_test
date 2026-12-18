"""Results name subjects in the test exam's own words (questions shared from another exam's bank)."""
from sqlalchemy import select

from app.models import Examination, Subject, Topic
from app.mocktests.analytics import ExamLabels


def _topic(db, subject_code, name, parent=None):
    subject = db.scalars(select(Subject).where(Subject.code == subject_code)).one()
    q = select(Topic).where(Topic.subject_id == subject.id, Topic.name == name)
    q = q.where(Topic.parent_id == _topic(db, subject_code, parent)[1].id) if parent else q.where(Topic.parent_id.is_(None))
    return subject, db.scalars(q).one()


def test_shared_question_is_named_under_the_exams_own_subject(db):
    gate_subject, pumps = _topic(db, "IDE", "Pump characteristics", parent="Wells and Pumps")
    snap = {"subject_id": gate_subject.id, "subject_name": gate_subject.name, "topic_id": pumps.id,
            "topic_name": pumps.name}
    bpsc = db.scalars(select(Examination).where(Examination.code == "BPSC_AE")).one()
    gate = db.scalars(select(Examination).where(Examination.code == "GATE_AG")).one()
    labels = ExamLabels(db)
    subject, topic = labels.names(bpsc.id, snap)
    assert subject != gate_subject.name and "BPSC" in subject and topic == "Hydraulic Machines and Soil Mechanics"
    assert labels.names(gate.id, snap) == (gate_subject.name, pumps.name)  # its own exam: unchanged


def test_unmatched_question_keeps_its_own_names(db):
    labels = ExamLabels(db)
    gate = db.scalars(select(Examination).where(Examination.code == "GATE_AG")).one()
    snap = {"subject_id": None, "subject_name": "Something", "topic_id": None, "topic_name": None}
    assert labels.names(gate.id, snap) == ("Something", None)
