"""Week 3: question bank — create/edit, validation, review and publishing, images, import, catalogue."""
import io

import pytest
from openpyxl import Workbook
from sqlalchemy import select

from app.models import Subject, Topic
from tests.test_student_portal import make_admin, signup_and_login

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


@pytest.fixture()
def admin(env, db):
    signup_and_login(env)
    make_admin(env, "asha@example.com")
    c = env["client"]
    fm = db.scalars(select(Subject).where(Subject.code == "FARM_MACHINERY")).one()
    tillage_topic = db.scalars(select(Topic).where(Topic.subject_id == fm.id, Topic.name == "Farm Machinery",
                                                   Topic.parent_id.is_(None))).one()
    return {"client": c, "env": env, "db": db, "subject": fm, "topic": tillage_topic}


def mcq(a, **changes):
    body = {
        "type": "MCQ", "stem": "Which implement is used for primary tillage?",
        "options": [{"content": "Mould board plough", "is_correct": True}, {"content": "Seed drill"},
                    {"content": "Sprayer"}, {"content": "Thresher"}],
        "difficulty": "easy", "subject_id": a["subject"].id, "topic_id": a["topic"].id,
        "exam_codes": ["gate_ag"], "solution": "It cuts and inverts the soil.",
    }
    body.update(changes)
    return body


def create(a, **changes):
    r = a["client"].post("/api/v1/admin/questions", json=mcq(a, **changes))
    assert r.status_code == 201, r.text
    return r.json()


def act(a, qid, action, note=None):
    return a["client"].post(f"/api/v1/admin/questions/{qid}/status", json={"action": action, "note": note})


# --- create, validate, edit ---

def test_students_cannot_manage_questions(env):
    signup_and_login(env)
    c = env["client"]
    assert c.get("/api/v1/admin/questions").status_code == 403
    assert c.get("/api/v1/admin/catalog/subjects").status_code == 403


def test_create_mcq_as_draft_with_revision(admin):
    q = create(admin)
    assert q["status"] == "draft" and q["version"] == 1 and q["exam_codes"] == ["GATE_AG"]
    assert [o["is_correct"] for o in q["options"]] == [True, False, False, False]
    revs = admin["client"].get(f"/api/v1/admin/questions/{q['public_id']}/revisions").json()
    assert revs[0]["version"] == 1 and revs[0]["snapshot"]["options"][0]["content"] == "Mould board plough"


@pytest.mark.parametrize("changes, message", [
    ({"options": [{"content": "A", "is_correct": True}, {"content": "B", "is_correct": True}]}, "exactly one correct"),
    ({"options": [{"content": "Only", "is_correct": True}]}, "at least 2 options"),
    ({"options": [{"content": "Same", "is_correct": True}, {"content": "same"}]}, "same text"),
    ({"type": "MSQ", "options": [{"content": "A"}, {"content": "B"}]}, "at least one correct"),
    ({"type": "NAT", "options": [], "nat_answer_min": 5, "nat_answer_max": 4}, "minimum is larger"),
    ({"type": "NAT", "options": []}, "answer range"),
    ({"stem": "   "}, "question text is empty"),
    ({"exam_codes": ["NOPE"]}, "Unknown examination: NOPE"),
    ({"source": "previous_year"}, "need the year"),
])
def test_invalid_questions_are_refused(admin, changes, message):
    r = admin["client"].post("/api/v1/admin/questions", json=mcq(admin, **changes))
    assert r.status_code == 422 and message in r.text


def test_topic_must_belong_to_subject(admin, db):
    other = db.scalars(select(Topic).where(Topic.subject_id != admin["subject"].id)).first()
    r = admin["client"].post("/api/v1/admin/questions", json=mcq(admin, topic_id=other.id))
    assert r.status_code == 422 and "does not belong" in r.text


def test_nat_and_msq_and_previous_year(admin):
    nat = create(admin, type="NAT", options=[], nat_answer_min="2.45", nat_answer_max="2.55", nat_unit="kW",
                 stem="Power required is ____ kW.", source="previous_year", pyq_exam_code="GATE_AG", pyq_year=2023,
                 pyq_reference="Q.41")
    assert nat["options"] == [] and nat["nat_unit"] == "kW" and nat["pyq_exam_code"] == "GATE_AG"
    msq = create(admin, type="MSQ", stem="Select the secondary tillage implements.",
                 options=[{"content": "Harrow", "is_correct": True}, {"content": "Cultivator", "is_correct": True},
                          {"content": "Subsoiler"}])
    assert sum(o["is_correct"] for o in msq["options"]) == 2


def test_duplicate_wording_is_a_warning(admin):
    create(admin)
    again = create(admin, stem="which implement is used for PRIMARY tillage ??")
    assert any("Possible duplicate" in w for w in again["warnings"])


def test_edit_keeps_history_and_changing_type_drops_options(admin):
    q = create(admin)
    c = admin["client"]
    r = c.put(f"/api/v1/admin/questions/{q['public_id']}",
              json=mcq(admin, type="NAT", options=[], nat_answer_min=3, nat_answer_max=3, stem="2 + 1 = ?",
                       change_note="Changed to NAT"))
    assert r.status_code == 200, r.text
    assert r.json()["version"] == 2 and r.json()["options"] == []
    revs = c.get(f"/api/v1/admin/questions/{q['public_id']}/revisions").json()
    assert [v["version"] for v in revs] == [2, 1] and revs[0]["change_note"] == "Changed to NAT"


# --- review and publishing ---

def test_review_workflow(admin):
    q = create(admin)
    qid = q["public_id"]
    assert act(admin, qid, "publish").status_code == 409  # must be in review first
    assert act(admin, qid, "submit").json()["status"] == "in_review"
    rejected = act(admin, qid, "reject")
    assert rejected.status_code == 422  # a reason is required
    back = act(admin, qid, "reject", "Option B is ambiguous").json()
    assert back["status"] == "draft" and back["review_note"] == "Option B is ambiguous"
    act(admin, qid, "submit")
    published = act(admin, qid, "publish").json()
    assert published["status"] == "published" and published["published_at"] and published["review_note"] is None
    entries = [e["action"] for e in admin["env"]["audit"].entries()]
    assert "question.publish" in entries and "question.reject" in entries


def test_publish_needs_topic_and_exam(admin):
    q = create(admin, topic_id=None, exam_codes=[])
    act(admin, q["public_id"], "submit")
    r = act(admin, q["public_id"], "publish")
    assert r.status_code == 422 and "topic" in r.text and "examination" in r.text


def test_editing_a_published_question_sends_it_back_to_review(admin):
    q = create(admin)
    act(admin, q["public_id"], "submit")
    act(admin, q["public_id"], "publish")
    r = admin["client"].put(f"/api/v1/admin/questions/{q['public_id']}", json=mcq(admin, stem="Edited wording?"))
    assert r.json()["status"] == "in_review" and "back in review" in r.json()["warnings"][0]


def test_archive_and_restore(admin):
    q = create(admin)
    assert act(admin, q["public_id"], "archive").json()["status"] == "archived"
    edit = admin["client"].put(f"/api/v1/admin/questions/{q['public_id']}", json=mcq(admin))
    assert edit.status_code == 409
    assert act(admin, q["public_id"], "restore").json()["status"] == "draft"


def test_list_filters_and_counts(admin, db):
    create(admin)
    create(admin, stem="What is the draft of a plough?", difficulty="difficult", exam_codes=["ICAR_PG"])
    c = admin["client"]
    page = c.get("/api/v1/admin/questions").json()
    assert page["total"] == 2 and page["status_counts"]["draft"] == 2
    assert c.get("/api/v1/admin/questions", params={"difficulty": "difficult"}).json()["total"] == 1
    assert c.get("/api/v1/admin/questions", params={"exam": "icar_pg"}).json()["total"] == 1
    assert c.get("/api/v1/admin/questions", params={"q": "draft plough"}).json()["total"] == 1
    assert c.get("/api/v1/admin/questions", params={"q": "100%_"}).json()["total"] == 0
    parent = admin["topic"].id
    sub = db.scalars(select(Topic).where(Topic.parent_id == parent)).first()
    create(admin, stem="A subtopic question?", topic_id=sub.id)
    assert c.get("/api/v1/admin/questions", params={"topic_id": parent}).json()["total"] == 3


# --- images ---

def test_image_upload_and_serving(admin):
    c = admin["client"]
    r = c.post("/api/v1/admin/media", files={"file": ("d.png", PNG, "image/png")}, params={"alt": "Plough [side]"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["markdown"] == f"![Plough side]({body['url']})"
    served = c.get(body["url"])
    assert served.status_code == 200 and served.content == PNG
    assert served.headers["content-type"] == "image/png" and served.headers["x-content-type-options"] == "nosniff"


@pytest.mark.parametrize("data", [b"<svg onload=alert(1)>", b"MZ\x90\x00not an image", b""])
def test_non_images_are_refused(admin, data):
    r = admin["client"].post("/api/v1/admin/media", files={"file": ("x.png", data, "image/png")})
    assert r.status_code == 422


def test_media_paths_cannot_escape_the_folder(admin):
    c = admin["client"]
    for key in ["..%2F..%2Fusers.csv", "abc.png", "0" * 32 + ".exe"]:
        assert c.get(f"/api/v1/media/{key}").status_code == 404


# --- import ---

def csv_bytes(*rows: str) -> bytes:
    header = "type,subject,topic,subtopic,difficulty,stem,option_a,option_b,option_c,option_d,correct,nat_min,nat_max,marks,exams,source,pyq_exam,pyq_year"
    return ("﻿" + "\n".join([header, *rows])).encode()


GOOD = [
    "MCQ,FARM_MACHINERY,Farm Machinery,Soil tillage,easy,Primary tillage implement?,Plough,Drill,Sprayer,Thresher,A,,,1,GATE_AG;ICAR_PG,,,",
    "MSQ,Soil and Water Conservation Engineering,,,medium,Mechanical measures?,Bunding,Strip cropping,Terracing,Mulching,\"A, C\",,,2,GATE_AG,,,",
    "NAT,ENGG_MATH,calculus,,hard,Integral of 2x from 0 to 1?,,,,,,1,,2,GATE_AG,,GATE_AG,2023",
]


def test_import_dry_run_then_create(admin):
    c = admin["client"]
    files = {"file": ("bank.csv", csv_bytes(*GOOD), "text/csv")}
    check = c.post("/api/v1/admin/questions-import", files=files).json()
    assert check["dry_run"] and check["rows"] == 3 and check["valid"] == 3 and check["created"] == 0, check
    assert c.get("/api/v1/admin/questions").json()["total"] == 0
    done = c.post("/api/v1/admin/questions-import", params={"dry_run": "false"}, files=files).json()
    assert done["created"] == 3
    items = c.get("/api/v1/admin/questions").json()["items"]
    assert {i["status"] for i in items} == {"draft"}
    nat = next(i for i in items if i["type"] == "NAT")
    full = c.get(f"/api/v1/admin/questions/{nat['public_id']}").json()
    assert full["nat_answer_min"] == full["nat_answer_max"] == "1.000000" or float(full["nat_answer_min"]) == 1
    assert full["source"] == "previous_year" and full["difficulty"] == "difficult"
    msq = next(i for i in items if i["type"] == "MSQ")
    assert [o["is_correct"] for o in c.get(f"/api/v1/admin/questions/{msq['public_id']}").json()["options"]] == [
        True, False, True, False]


def test_import_is_all_or_nothing_with_row_numbers(admin):
    bad = [
        GOOD[0],
        "MCQ,NO_SUCH,,,easy,Stem?,A,B,,,A,,,1,,,,",
        "MCQ,FARM_MACHINERY,Farm Machinery,,easy,Two correct?,A,B,,,\"A,B\",,,1,,,,",
        "MCQ,FARM_MACHINERY,Farm Machinery,,easy,Bad letter?,A,B,,,D,,,1,,,,",
    ]
    r = admin["client"].post("/api/v1/admin/questions-import", params={"dry_run": "false"},
                             files={"file": ("bad.csv", csv_bytes(*bad), "text/csv")}).json()
    assert r["created"] == 0 and r["valid"] == 1
    by_row = {e["row"]: " ".join(e["messages"]) for e in r["errors"]}
    assert "Unknown subject" in by_row[3] and "exactly one correct" in by_row[4] and "option(s) D" in by_row[5]
    assert admin["client"].get("/api/v1/admin/questions").json()["total"] == 0


def test_import_flags_duplicates_inside_the_file(admin):
    r = admin["client"].post("/api/v1/admin/questions-import",
                             files={"file": ("d.csv", csv_bytes(GOOD[0], GOOD[0]), "text/csv")}).json()
    assert any("row 2 of this file" in " ".join(w["messages"]) for w in r["warnings"])


def test_import_excel(admin):
    wb = Workbook()
    ws = wb.active
    ws.append(["Type", "Subject", "Topic", "Stem", "Option A", "Option B", "Correct", "Exams", "pyq_year"])
    ws.append(["MCQ", "FARM_MACHINERY", "Farm Machinery", "Excel question?", "Yes", "No", "A", "GATE_AG", None])
    ws.append(["NAT", "ENGG_MATH", "Calculus", "Answer is 0.1", None, None, None, "GATE_AG", None])
    ws["H3"] = "GATE_AG"
    ws.append([])
    buf = io.BytesIO()
    wb.save(buf)
    # NAT row has no answer: reported, nothing created
    r = admin["client"].post("/api/v1/admin/questions-import", params={"dry_run": "false"},
                             files={"file": ("bank.xlsx", buf.getvalue(), "application/octet-stream")}).json()
    assert r["rows"] == 2 and r["created"] == 0 and r["errors"][0]["row"] == 3


def test_import_rejects_unreadable_files(admin):
    c = admin["client"]
    assert c.post("/api/v1/admin/questions-import", files={"file": ("x.pdf", b"%PDF", "application/pdf")}).status_code == 422
    assert c.post("/api/v1/admin/questions-import",
                  files={"file": ("x.csv", "stem,foo\n".encode(), "text/csv")}).status_code == 422
    latin = "type,subject,stem\nMCQ,FARM_MACHINERY,caf\xe9\n".encode("latin-1")
    r = c.post("/api/v1/admin/questions-import", files={"file": ("x.csv", latin, "text/csv")})
    assert r.status_code == 422 and "UTF-8" in r.text
    template = c.get("/api/v1/admin/questions-import/template.csv")
    assert template.status_code == 200 and template.text.lstrip("﻿").startswith("type,subject,topic")


def test_template_rows_import_cleanly(admin):
    c = admin["client"]
    template = c.get("/api/v1/admin/questions-import/template.csv").content
    r = c.post("/api/v1/admin/questions-import", files={"file": ("t.csv", template, "text/csv")}).json()
    assert r["valid"] == 3 and not r["errors"], r


# --- catalogue management ---

def test_catalogue_topics_and_seed_keeps_admin_changes(admin, db):
    from app.seed.run import seed

    c = admin["client"]
    r = c.post("/api/v1/admin/catalog/subjects/FARM_MACHINERY/topics", json={"name": "Precision Agriculture"})
    assert r.status_code == 201
    new = next(t for t in r.json()["topics"] if t["name"] == "Precision Agriculture")
    sub = c.post("/api/v1/admin/catalog/subjects/FARM_MACHINERY/topics",
                 json={"name": "Drones", "parent_id": new["id"]}).json()
    assert [s["name"] for t in sub["topics"] if t["id"] == new["id"] for s in t["subtopics"]] == ["Drones"]
    assert c.post("/api/v1/admin/catalog/subjects/FARM_MACHINERY/topics",
                  json={"name": "precision agriculture"}).status_code == 409
    renamed = c.patch(f"/api/v1/admin/catalog/topics/{admin['topic'].id}", json={"name": "Farm Machinery (renamed)"})
    assert renamed.status_code == 200

    seed(db)  # re-running the seed keeps admin additions and edits
    db.commit()
    names = [t.name for t in db.scalars(select(Topic).where(Topic.subject_id == admin["subject"].id))]
    assert "Precision Agriculture" in names and "Drones" in names and "Farm Machinery (renamed)" in names


def test_topic_in_use_cannot_be_deleted(admin):
    q = create(admin)
    c = admin["client"]
    r = c.delete(f"/api/v1/admin/catalog/topics/{admin['topic'].id}")
    assert r.status_code == 409
    assert q["topic_id"] == admin["topic"].id


def test_exam_management(admin, db):
    from app.seed.run import seed

    c = admin["client"]
    created = c.post("/api/v1/admin/catalog/examinations", json={
        "code": "mpsc_ae", "name": "Maharashtra PSC - Agricultural Engineering", "short_name": "MPSC AE",
        "category_code": "state_ae"})
    assert created.status_code == 201, created.text
    linked = c.put("/api/v1/admin/catalog/examinations/MPSC_AE/subjects", json=[
        {"subject_code": "GEN_HINDI", "is_general": True}, {"subject_code": "FARM_MACHINERY"}]).json()
    assert [(s["subject_code"], s["is_general"]) for s in linked["subjects"]] == [
        ("FARM_MACHINERY", False), ("GEN_HINDI", True)]
    assert c.patch("/api/v1/admin/catalog/examinations/RPSC_AE", json={"description": "Edited"}).status_code == 200

    seed(db)
    db.commit()
    exams = {e["code"]: e for e in c.get("/api/v1/admin/catalog/examinations").json()}
    assert exams["MPSC_AE"]["is_active"] is True  # not retired by the seed
    assert exams["RPSC_AE"]["description"] == "Edited"
    public = c.get("/api/v1/examinations/MPSC_AE").json()
    assert public["category"]["code"] == "STATE_AE"


def test_starter_question_bank_imports_cleanly(admin):
    """question_bank/gate_ag/starter_questions.csv must always import with no errors."""
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "question_bank" / "gate_ag" / "starter_questions.csv"
    c = admin["client"]
    files = {"file": (path.name, path.read_bytes(), "text/csv")}
    r = c.post("/api/v1/admin/questions-import", params={"dry_run": "false"}, files=files).json()
    assert not r["errors"], r["errors"]
    assert r["created"] == 18
    page = c.get("/api/v1/admin/questions", params={"page_size": 100}).json()
    assert {i["type"] for i in page["items"]} == {"MCQ", "MSQ", "NAT"}
    assert all(i["topic_id"] for i in page["items"])  # every starter question has a topic
