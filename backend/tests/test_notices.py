"""Exam notifications: read from official websites, shown on the home page only after an admin approves them."""
from datetime import date

from app.core import clock
from app.models import ExamNotice, NoticeSource
from app.notices import fetch
from tests.test_questions import admin  # noqa: F401  (fixture)

BPSC_PAGE = """
<a href="/">Home</a>
<a href="https://bpsc.bihar.gov.in/wp-content/uploads/BPSC_content/Notices/Advt-12-2026-AE-Agriculture_BPSC-20261201-x.pdf">
  Advertisement: Assistant Engineer (Agriculture Engineering), Agriculture Department (Advt. No. 12/2026)</a>
<a href="/wp-content/uploads/BPSC_content/Notices/Results-132026-Prosecution-Officer_BPSC-20261110-y.pdf">
  Results : Prosecution Officer (Preliminary) Competitive Examination. (Advt. No. 13/2026)</a>
<a href="/wp-content/uploads/x.pdf">Short</a>
"""
GATE_PAGE = """<a href="/eligibility_criteria">Eligibility Criteria for all candidates</a>
<div class="notif-ticker"><div class="ticker-track">
<span class="ticker-item"> The syllabi for the GATE 2027 test papers have been revised. Candidates are advised to
  <a href="/exam_papers_and_syllabus"><span class="highlight">check the updated syllabi.</span></a> </span>
<span class="ticker-sep"></span>
<!-- <span class="ticker-item">An old window, taken off the page <a href="/old">here</a></span> -->
<span class="ticker-item"> The syllabi for the GATE 2027 test papers have been revised. Candidates are advised to
  <a href="/exam_papers_and_syllabus"><span class="highlight">check the updated syllabi.</span></a> </span>
</div></div>"""


def fake(url):
    if "bpsc" in url:
        return BPSC_PAGE
    if "gate" in url:
        return GATE_PAGE
    raise RuntimeError("offline")


def test_notices_wait_for_approval_then_show_on_the_home_page(admin, client):  # noqa: F811
    db, c = admin["db"], admin["client"]
    assert {r["source"]: r["new"] for r in fetch.read_all(db, fake)} == {"bpsc": 2, "gate": 1}
    assert {r["source"]: r["new"] for r in fetch.read_all(db, fake)} == {"bpsc": 0, "gate": 0}  # no duplicates

    page = c.get("/api/v1/admin/notices").json()
    assert page["counts"] == {"pending": 3, "approved": 0, "hidden": 0}
    agri = next(n for n in page["items"] if "Agriculture" in n["title"])
    other = next(n for n in page["items"] if "Prosecution" in n["title"])
    assert agri["relevant"] and not other["relevant"] and agri["published_on"] == "2026-12-01"
    assert agri["exam_code"] == "BPSC_AE" and agri["url"].endswith(".pdf")
    assert len(c.get("/api/v1/admin/notices", params={"relevant_only": True}).json()["items"]) == 2  # + GATE
    assert all(s["warning"] is None for s in page["sources"])

    assert client.get("/api/v1/notices").json() == []  # nothing public before approval
    assert c.patch(f"/api/v1/admin/notices/{agri['id']}", json={"status": "approved"}).status_code == 200
    assert c.patch(f"/api/v1/admin/notices/{other['id']}", json={"status": "hidden"}).status_code == 200
    shown = client.get("/api/v1/notices").json()
    assert [n["title"] for n in shown] == [agri["title"]]

    # Typed in by an admin: shown at once; past its end date it disappears.
    r = c.post("/api/v1/admin/notices", json={"title": "ICAR AIEEA PG 2027: application form open",
                                                "url": "https://example.gov.in/icar.pdf", "exam_code": "ICAR_PG",
                                                "published_on": "2026-12-15", "show_until": "2026-12-01"})
    assert r.status_code == 201 and r.json()["status"] == "approved"
    assert len(client.get("/api/v1/notices").json()) == 1  # expired already
    c.patch(f"/api/v1/admin/notices/{r.json()['id']}", json={"show_until": None})
    assert len(client.get("/api/v1/notices").json()) == 2

    # The public notices pages: every approved one, its own page; pending and hidden ones are not found.
    assert len(client.get("/api/v1/notices/all").json()) == 2  # past ones stay listed too
    assert [n["exam_code"] for n in client.get("/api/v1/notices/all", params={"exam": "icar_pg"}).json()] == ["ICAR_PG"]
    assert client.get(f"/api/v1/notices/{agri['id']}").json()["title"] == agri["title"]
    assert client.get(f"/api/v1/notices/{other['id']}").status_code == 404


def test_a_broken_website_is_reported_on_the_admin_page(admin):  # noqa: F811
    db, c = admin["db"], admin["client"]
    fetch.read_all(db, lambda url: (_ for _ in ()).throw(RuntimeError("timed out")))
    assert db.get(NoticeSource, "bpsc").last_error == "RuntimeError: timed out"
    sources = c.get("/api/v1/admin/notices").json()["sources"]
    assert all("timed out" in s["warning"] for s in sources)
    fetch.read_all(db, lambda url: "<html>new design, no links</html>")
    assert all("no notice links" in s["warning"] for s in c.get("/api/v1/admin/notices").json()["sources"])


def test_notices_about_our_exams_come_before_other_approved_ones(client, db):
    for title, relevant, day in (("Post in another department", False, 7), ("Our exam's syllabus", True, 1)):
        db.add(ExamNotice(source="gate", title=title, url=f"https://example.org/{day}", status="approved",
                          relevant=relevant, published_on=date(2026, 12, day), found_at=clock.now()))
    db.commit()
    assert [n["title"] for n in client.get("/api/v1/notices").json()] == ["Our exam's syllabus", "Post in another department"]
