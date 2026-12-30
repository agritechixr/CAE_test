"""Exam notifications: read from official websites, shown on the home page only after an admin approves them."""
from datetime import date

import pytest

from app.core import clock
from app.models import ExamNotice, NoticeSource
from app.notices import fetch, sources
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


JOBS_PAGE = """<ul><li><a href="/vacancies">Recruitment / Vacancy</a></li></ul><table>
<tr><td>1</td><td>Walk-in-interview on 12.01.2027 for the post of Young Professional-II (farm machinery)</td>
  <td><a href='/yp two.pdf'>Download 2 MB</a></td></tr>
<tr><td>2</td><td>Walk-in-interview on 02.11.2026 for the post of SRF</td><td><a href="/srf.pdf">Download</a></td></tr>
<tr><td>3</td><td>Result of the interview for the post of Project Associate held on 28.12.2026</td><td><a href="/r.pdf">View</a></td></tr>
</table><a href="/a.pdf">Engagement of one Project Assistant (undated notice)</a>
<a href="/b.pdf">Engagement of one Field Assistant (undated notice)</a>
<a href="/c.pdf">Engagement of one Research Associate (undated notice)</a>
<a href="/d.pdf">Engagement of one Senior Research Fellow (undated notice)</a>"""
STATE_PAGE = """<a href="/1">Assistant Agriculture Engineer (Advt. No. 08 of 2026-27)</a>
<a href="/2">Assistant Engineer (Civil), Class-2, Advt. No. 9 of 2026-27</a>
<a href="/3">Junior Engineer examination 2026, dated 10-12-2026</a>
<a href="/4">Agriculture Officer, advertisement dated 04-03-2025</a>
<a href="/5">Staff Nurse, advertisement dated 10-12-2026</a>"""


@pytest.fixture
def two_sources(monkeypatch):
    monkeypatch.setattr(fetch, "SOURCES", fetch.SOURCES[:2])


def fake(url):
    if "bpsc" in url:
        return BPSC_PAGE
    if "gate" in url:
        return GATE_PAGE
    raise RuntimeError("offline")


def test_notices_wait_for_approval_then_show_on_the_home_page(admin, client, two_sources):  # noqa: F811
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


def test_a_broken_website_is_reported_on_the_admin_page(admin, two_sources):  # noqa: F811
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


def _source(code):
    return next(s for s in sources.SOURCES if s.code == code)


def _titles(db, code, status="pending"):
    return [n.title for n in db.query(ExamNotice).filter_by(source=code, status=status).order_by(ExamNotice.id)]


def test_project_posts_are_read_from_tables_without_old_ones_and_results(admin, client, monkeypatch):  # noqa: F811
    db, c = admin["db"], admin["client"]
    monkeypatch.setattr(fetch.clock, "now", lambda now=clock.now(): now.replace(year=2026, month=12, day=30, hour=9))
    src = _source("cssri")
    fetch.read_source(db, src, lambda url: JOBS_PAGE)
    shown = _titles(db, "cssri")
    assert shown[0] == "CSSRI Karnal: Walk-in-interview on 12.01.2027 for the post of Young Professional-II (farm machinery)"
    assert len(shown) == 4  # + the first three without a date; the 4th undated one is taken as old at the first read
    assert _titles(db, "cssri", "hidden") == ["CSSRI Karnal: Engagement of one Senior Research Fellow (undated notice)"]
    row = db.query(ExamNotice).filter_by(source="cssri").first()
    assert row.url == "https://cssri.res.in/yp%20two.pdf" and row.relevant and row.show_until == date(2027, 1, 29)

    # Read again: nothing twice; an undated notice added later waits for approval.
    later = JOBS_PAGE + '<a href="/e.pdf">Engagement of one Laboratory Technical Assistant</a>'
    assert fetch.read_source(db, src, lambda url: later)["new"] == 1

    # Approved: after the exam notices on the home page, and no phone alert.
    sent = []
    monkeypatch.setattr("app.push.enqueue", lambda *a, **k: sent.append(a))
    assert c.patch(f"/api/v1/admin/notices/{row.id}", json={"status": "approved"}).status_code == 200
    db.add(ExamNotice(source="gate", title="GATE notice", url="https://example.org/g", status="approved", relevant=False,
                      published_on=date(2026, 1, 1), found_at=clock.now()))
    db.commit()
    assert [n["title"] for n in client.get("/api/v1/notices").json()] == ["GATE notice", row.title] and sent == []


def test_state_commissions_give_only_farm_posts(admin, monkeypatch):  # noqa: F811
    db = admin["db"]
    monkeypatch.setattr(fetch.clock, "now", lambda now=clock.now(): now.replace(year=2026, month=12, day=30, hour=9))
    fetch.read_source(db, _source("opsc"), lambda url: STATE_PAGE)
    assert _titles(db, "opsc") == ["Odisha: OPSC: Assistant Agriculture Engineer (Advt. No. 08 of 2026-27)",
                                   "Odisha: OPSC: Junior Engineer examination 2026, dated 10-12-2026"]


def test_dates_in_titles_and_addresses():
    today = date(2026, 12, 30)
    assert fetch.is_old("Walk-in on 6 October 2026", "", today) and fetch.is_old("Interview 05/2023", "", today)
    assert fetch.is_old("Interview on 21st Dec, 2026", "", today) is False
    assert fetch.is_old("Young Professional-II", "https://x.in/YP_23122026.pdf", today) is False
    assert fetch.is_old("Young Professional-II", "https://x.in/uploads/2026/06/yp.pdf", today)
    assert fetch.is_old("Young Professional-II", "https://x.in/yp.pdf", today) is None


def test_every_source_has_its_own_code_and_a_safe_address(admin):  # noqa: F811
    codes = [s.code for s in sources.SOURCES]
    assert len(codes) == len(set(codes)) and all(len(c) <= 40 for c in codes)
    assert all(s.url.startswith("https://") for s in sources.SOURCES)
    page = admin["client"].get("/api/v1/admin/notices").json()
    assert {s["group"] for s in page["sources"]} == {sources.NATIONAL, sources.STATE, sources.UNIVERSITY, sources.ICAR}
    assert page["by_hand"]
