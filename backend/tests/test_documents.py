"""Document library, PDF extraction, JSON import, question IDs and the AI-generated source."""
import io
import json
import zipfile
from pathlib import Path

import pymupdf
import pytest

from app.questions.extract import extract
from tests.test_questions import admin, create, mcq  # noqa: F401  (fixture)
from tests.test_student_portal import signup_and_login


def make_pdf(pages: list[list[str]]) -> bytes:
    doc = pymupdf.open()
    for lines in pages:
        page = doc.new_page()
        y = 50
        for line in lines:
            page.insert_text((50, y), line, fontsize=10)
            y += 14
    data = doc.tobytes()
    doc.close()
    return data


PAPER = make_pdf([
    ["Instructions", "1. This booklet contains 2 questions.", "2. All questions carry equal marks.",
     "3. Use a black pen."],
    ["1. Which implement is used for primary tillage?", "(a) Mould board plough", "(b) Seed drill",
     "(c) Sprayer", "(d) Thresher", "Answer: a", "Explanation: It cuts and inverts the soil.",
     "2. Match List-I with List-II :", "a. Plough", "1. Tillage", "b. Drill", "2. Sowing",
     "(A) a-1 b-2", "(B) a-2 b-1", "(C) both 1", "(D) both 2", "Ans. (A)"],
])


def upload(c, data=PAPER, name="gate_2024.pdf", **form):
    fields = {"title": "GATE AG 2024", "kind": "pyq_paper", "exam_code": "GATE_AG", "year": "2024"}
    fields.update(form)
    return c.post("/api/v1/admin/documents", files={"file": (name, data, "application/pdf")}, data=fields)


# --- extractor ---

def test_extractor_reads_questions_answers_and_skips_instructions():
    x = extract(PAPER)
    assert x.pages == 2
    assert [c.number for c in x.candidates] == [1, 2]
    q1, q2 = x.candidates
    assert q1.question == "Which implement is used for primary tillage?"
    assert q1.options[0] == ("A", "Mould board plough") and len(q1.options) == 4
    assert q1.correct_answer == ["A"] and q1.explanation == "It cuts and inverts the soil."
    assert q1.page == 2
    assert "a. Plough" in q2.question and "2. Sowing" in q2.question  # table rows stay in the stem
    assert len(q2.options) == 4 and q2.correct_answer == ["A"]
    assert any("Match-the-list" in w for w in q2.warnings)
    assert any("instructions" in n for n in x.notes)


def test_extractor_warns_about_missing_answers_and_scans():
    x = extract(make_pdf([["1. A question?", "(a) one", "(b) two"]]))
    warnings = " ".join(x.candidates[0].warnings)
    assert "No answer" in warnings and "Only 2 options" in warnings
    assert any("scanned" in n for n in x.notes)


def test_scanned_pages_are_read_with_ocr(monkeypatch):
    from app.questions import ocr
    scan = make_pdf([["Booklet"], ["x"]])  # pages with (almost) no text layer, like a scan
    seen = {}

    def fake_read(doc, pages):
        seen["pages"] = pages
        return {2: ["5. Which pump lifts water by centrifugal force?", "(a) Centrifugal pump", "(b) Hand pump",
                    "(c) Piston pump", "(d) Chain pump"]}
    monkeypatch.setattr(ocr, "read_pages", fake_read)
    x = extract(scan)
    assert seen["pages"] == [1, 2]
    assert [c.number for c in x.candidates] == [5] and x.candidates[0].options[0] == ("A", "Centrifugal pump")
    assert x.candidates[0].warnings[0].startswith("Read by OCR")
    assert any("text recognition (OCR)" in n for n in x.notes)


def test_ocr_reads_two_columns_in_order():
    from app.questions.ocr import reading_order
    line = lambda t, x, y, w=0.4: {"t": t, "x": x, "y": y, "w": w}  # noqa: E731
    page = [line("Heading across the page", 0.05, 0.02, 0.9),
            line("R1", 0.55, 0.10), line("L1", 0.05, 0.10), line("L2", 0.05, 0.20), line("R2", 0.55, 0.20),
            line("L3", 0.05, 0.30), line("R3", 0.55, 0.30)]
    assert reading_order(page) == ["Heading across the page", "L1", "L2", "L3", "R1", "R2", "R3"]


def test_answer_key_layouts():
    from app.questions import answer_key as ak
    pairs = ak.parse("Answer Key\n1. B  2. (c)  3-A  4 : d  5 a, c  6 Deleted")
    assert pairs.answers == {1: ["B"], 2: ["C"], 3: ["A"], 4: ["D"], 5: ["A", "C"]} and pairs.dropped == {6}
    cells = ak.parse("Q.No\nAnswer\n1\nB\n2\nC\n3\nA")
    assert cells.answers == {1: ["B"], 2: ["C"], 3: ["A"]}
    rows = ak.parse("Q.No. 1 2 3 4 5 6\nAns. B C A D * A")
    assert rows.answers == {1: ["B"], 2: ["C"], 3: ["A"], 4: ["D"], 6: ["A"]} and rows.dropped == {5}
    assert ak.parse("1 (3) 2 (1) 3 (4)").answers == {1: ["C"], 2: ["A"], 3: ["D"]}


def test_extract_with_a_separate_answer_key(admin):
    c = admin["client"]
    paper = upload(c, data=make_pdf([["1. First question?", "(a) one", "(b) two", "(c) three", "(d) four",
                                      "2. Second question?", "(a) one", "(b) two", "(c) three", "(d) four",
                                      "Ans. (A)"]])).json()
    key = upload(c, data=make_pdf([["Final answer key", "Q.No. 1 2 3", "Ans. C B D"]]), name="key.pdf",
                 kind="answer_key").json()
    x = c.post(f"/api/v1/admin/documents/{paper['public_id']}/extract", json={"key_document": key["public_id"]}).json()
    q1, q2 = x["candidates"]
    assert q1["correct_answer"] == ["C"] and q1["warnings"][0] == "Answer C taken from the answer key."
    assert q2["correct_answer"] == ["B"] and "the key's answer is used" in q2["warnings"][0]
    assert any(n.startswith("Answer key: 3 answers") for n in x["notes"])
    pasted = c.post(f"/api/v1/admin/documents/{paper['public_id']}/extract", json={"key_text": "1-d 2-a"}).json()
    assert [q["correct_answer"] for q in pasted["candidates"]] == [["D"], ["A"]]
    assert c.post(f"/api/v1/admin/documents/{paper['public_id']}/extract").status_code == 200  # key optional


def test_extractor_refuses_non_pdfs():
    from app.questions.extract import ExtractionError
    with pytest.raises(ExtractionError):
        extract(b"not a pdf")


# --- document library ---

def test_documents_are_admin_only(env):
    signup_and_login(env)
    c = env["client"]
    assert c.get("/api/v1/admin/documents").status_code == 403
    assert upload(c).status_code == 403


def test_upload_list_download_and_dedupe(admin):
    c = admin["client"]
    r = upload(c)
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc["kind"] == "pyq_paper" and doc["exam_code"] == "GATE_AG" and doc["year"] == 2024
    assert doc["page_count"] == 2 and doc["question_count"] == 0
    assert [d["title"] for d in c.get("/api/v1/admin/documents", params={"exam": "gate_ag"}).json()] == ["GATE AG 2024"]
    assert c.get("/api/v1/admin/documents", params={"year": 2020}).json() == []

    f = c.get(f"/api/v1/admin/documents/{doc['public_id']}/file")
    assert f.status_code == 200 and f.content == PAPER
    assert f.headers["content-type"] == "application/pdf"
    assert f.headers["content-disposition"].startswith("inline")
    assert f.headers["cache-control"] == "private, no-store" and f.headers["x-content-type-options"] == "nosniff"
    # Stored outside the public media folder, under a random key.
    stored = list(Path(admin["env"]["settings"].documents_dir).rglob("*.pdf"))
    assert len(stored) == 1 and "gate_2024" not in stored[0].name

    again = upload(c, title="Copy")
    assert again.status_code == 409 and "GATE AG 2024" in again.json()["detail"]


@pytest.mark.parametrize("data,name", [(b"<html>hi</html>", "x.pdf"), (b"PK\x03\x04junk", "x.docx"), (b"", "x.pdf")])
def test_only_pdf_and_docx_are_accepted(admin, data, name):
    assert upload(admin["client"], data=data, name=name).status_code == 422


def test_docx_is_stored_but_not_extracted(admin):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", "<w:document/>")
    c = admin["client"]
    r = upload(c, data=buf.getvalue(), name="notes.docx", kind="notes", title="Notes")
    assert r.status_code == 201 and r.json()["content_type"].endswith("wordprocessingml.document")
    f = c.get(f"/api/v1/admin/documents/{r.json()['public_id']}/file")
    assert f.headers["content-disposition"].startswith("attachment")
    assert c.post(f"/api/v1/admin/documents/{r.json()['public_id']}/extract").status_code == 422


def test_unknown_exam_and_metadata_edit(admin):
    c = admin["client"]
    assert upload(c, exam_code="NOPE").status_code == 422
    doc = upload(c).json()
    r = c.patch(f"/api/v1/admin/documents/{doc['public_id']}", json={"paper": "Set A", "exam_code": None})
    assert r.status_code == 200 and r.json()["paper"] == "Set A" and r.json()["exam_code"] is None
    assert r.json()["year"] == 2024  # untouched


def test_extract_then_create_drafts_linked_to_the_document(admin):
    c = admin["client"]
    doc = upload(c).json()
    x = c.post(f"/api/v1/admin/documents/{doc['public_id']}/extract").json()
    assert len(x["candidates"]) == 2 and x["document"]["last_extracted_at"]
    cand = x["candidates"][0]
    item = {
        "exam": ["GATE_AG"], "subject": "FARM_MACHINERY", "topic": "Farm Machinery", "type": "MCQ",
        "question": cand["question"], "options": cand["options"], "correct_answer": cand["correct_answer"],
        "explanation": cand["explanation"], "difficulty": "Easy",
        "source": {"type": "PYQ", "exam": "GATE_AG", "year": 2024, "reference": "Q.1",
                   "document_id": doc["public_id"], "page": cand["page"]},
    }
    check = c.post("/api/v1/admin/questions-import/json", json={"questions": [item]}).json()
    assert check["valid"] == 1 and check["created"] == 0, check
    done = c.post("/api/v1/admin/questions-import/json", params={"dry_run": "false"},
                  json={"file_name": "gate_2024.pdf", "questions": [item]}).json()
    assert done["created"] == 1, done

    listed = c.get("/api/v1/admin/questions").json()["items"][0]
    assert listed["code"] == "AG-FARMMACH-0001" and listed["status"] == "draft"
    q = c.get(f"/api/v1/admin/questions/{listed['public_id']}").json()
    assert q["source"] == "previous_year" and q["source_page"] == 2
    assert q["source_document_title"] == "GATE AG 2024"
    assert c.get(f"/api/v1/admin/documents/{doc['public_id']}").json()["question_count"] == 1
    # The paper is kept while questions point to it.
    assert c.delete(f"/api/v1/admin/documents/{doc['public_id']}").status_code == 409


def test_delete_unused_document_removes_the_file(admin):
    c = admin["client"]
    doc = upload(c).json()
    assert c.delete(f"/api/v1/admin/documents/{doc['public_id']}").status_code == 204
    assert c.get(f"/api/v1/admin/documents/{doc['public_id']}").status_code == 404
    assert not list(Path(admin["env"]["settings"].documents_dir).rglob("*.pdf"))


# --- JSON import, question IDs, AI-generated ---

def json_item(**changes):
    item = {"subject": "FARM_MACHINERY", "topic": "Farm Machinery", "type": "MCQ", "question": "Primary tillage?",
            "options": ["Plough", "Drill", "Sprayer", "Thresher"], "correct_answer": "A", "difficulty": "medium",
            "exam": "GATE_AG", "status": "published"}
    item.update(changes)
    return item


def test_json_file_import_with_custom_ids(admin):
    c = admin["client"]
    data = json.dumps({"questions": [json_item(question_id="ag-fm-0100"),
                                     json_item(question="Sowing implement?", correct_answer=["B"])]}).encode()
    r = c.post("/api/v1/admin/questions-import", params={"dry_run": "false"},
               files={"file": ("bank.json", data, "application/json")}).json()
    assert r["created"] == 2, r
    codes = sorted(i["code"] for i in c.get("/api/v1/admin/questions").json()["items"])
    assert codes == ["AG-FARMMACH-0001", "AG-FM-0100"]
    assert {i["status"] for i in c.get("/api/v1/admin/questions").json()["items"]} == {"draft"}
    found = c.get("/api/v1/admin/questions", params={"q": "AG-FM-0100"}).json()
    assert found["total"] == 1


def test_question_ids_must_be_unique(admin):
    c = admin["client"]
    create(admin, code="AG-FM-0007")
    r = c.post("/api/v1/admin/questions", json=mcq(admin, code="AG-FM-0007", stem="Another question?"))
    assert r.status_code == 422 and "AG-FM-0007" in r.text
    twice = c.post("/api/v1/admin/questions-import/json",
                   json={"questions": [json_item(question_id="AG-X-1"), json_item(question_id="AG-X-1",
                                                                                   question="Other?")]}).json()
    assert twice["errors"] and "AG-X-1" in json.dumps(twice["errors"])
    assert c.post("/api/v1/admin/questions", json=mcq(admin, code="bad id!")).status_code == 422


def test_automatic_ids_count_up_per_subject(admin):
    first, second = create(admin), create(admin, stem="Which implement sows seeds in rows?")
    assert (first["code"], second["code"]) == ("AG-FARMMACH-0001", "AG-FARMMACH-0002")


def test_ai_generated_questions_need_a_solution_to_publish(admin):
    q = create(admin, source="ai_generated", solution="")
    assert q["source"] == "ai_generated"
    admin["client"].post(f"/api/v1/admin/questions/{q['public_id']}/status", json={"action": "submit"})
    r = admin["client"].post(f"/api/v1/admin/questions/{q['public_id']}/status", json={"action": "publish"})
    assert r.status_code == 422 and "solution" in r.text.lower()
    listed = admin["client"].get("/api/v1/admin/questions", params={"source": "ai_generated"}).json()
    assert listed["total"] == 1
