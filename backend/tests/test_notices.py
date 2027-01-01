"""Exam notifications: read from official websites, shown on the home page only after an admin approves them."""
from datetime import date, timedelta

import pytest

from app.core import clock
from app.models import ExamNotice, NoticeSource
from app.notices import fetch, sources
from tests.test_questions import admin  # noqa: F401  (fixture)

BPSC_PAGE = """
<a href="/">Home</a>
<a href="https://bpsc.bihar.gov.in/wp-content/uploads/BPSC_content/Notices/Advt-12-2026-AE-Agriculture_BPSC-20261201-x.pdf">
  Advertisement: Assistant Engineer (Agriculture Engineering), Agriculture Department (Advt. No. 12/2026)</a>
<a href="/wp-content/uploads/BPSC_content/Notices/Results-132026-Prosecution-Officer_BPSC-20261210-y.pdf">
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


@pytest.fixture(autouse=True)
def no_web(monkeypatch):
    """No test asks a real website for a file's date."""
    monkeypatch.setattr(fetch, "file_days", lambda urls: {})


@pytest.fixture
def two_sources(monkeypatch):
    monkeypatch.setattr(fetch, "SOURCES", fetch.SOURCES[:2])
    monkeypatch.setattr(fetch.clock, "now", lambda now=clock.now(): now.replace(year=2026, month=12, day=30, hour=9))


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
    today = clock.now().date()  # recent dates: notices older than a month are not shown
    for title, relevant, day in (("Post in another department", False, 1), ("Our exam's syllabus", True, 7)):
        db.add(ExamNotice(source="gate", title=title, url=f"https://example.org/{day}", status="approved",
                          relevant=relevant, published_on=today - timedelta(days=day), found_at=clock.now()))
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
                      published_on=date(2026, 12, 20), found_at=clock.now()))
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


def test_nothing_older_than_a_month_is_kept(admin, monkeypatch):  # noqa: F811
    from datetime import timedelta
    db = admin["db"]
    monkeypatch.setattr(fetch.clock, "now", lambda now=clock.now(): now.replace(year=2026, month=12, day=30, hour=9))
    page = """<a href="/old.pdf">Engagement of one Project Assistant</a><a href="/new.pdf">Engagement of one Field Assistant</a>
      <a href="/page">Engagement of one Research Associate</a>
      <a href="/up/20261120.pdf">Walk-in-interview on 05.01.2027 for the post of SRF</a>"""
    asked = []
    monkeypatch.setattr(fetch, "file_days", lambda urls: asked.append(urls) or {
        "https://cssri.res.in/old.pdf": date(2026, 11, 29), "https://cssri.res.in/new.pdf": date(2026, 11, 30)})
    src = _source("cssri")
    src = type(src)(**{**src.__dict__, "url": "https://cssri.res.in/"})
    assert fetch.read_source(db, src, lambda url: page)["new"] == 2
    rows = {n.url.rsplit("/", 1)[1]: n for n in db.query(ExamNotice).filter_by(source="cssri")}
    assert {k: n.status for k, n in rows.items()} == {"old.pdf": "hidden", "new.pdf": "pending", "page": "pending", "20261120.pdf": "hidden"}
    assert rows["new.pdf"].published_on == date(2026, 11, 30) and rows["page"].published_on is None
    fetch.read_source(db, src, lambda url: page)
    assert asked[-1] == []  # known ones are not asked about again

    # BPSC and GATE have the same limit; a month in the waiting list is the end too, unless an admin put it there.
    fetch.read_source(db, _source("bpsc"), lambda url: BPSC_PAGE.replace("20261201", "20261129"))
    assert [t[:7] for t in _titles(db, "bpsc")] == ["Results"]  # 10 December; the one of 29 November is left out
    rows["page"].found_at = fetch.clock.now() - timedelta(days=31)
    db.commit()
    assert fetch.hide_old(db, date(2026, 12, 30)) == 1 and rows["page"].status == "hidden"
    rows["page"].status, rows["page"].decided_at = "approved", fetch.clock.now()  # an approved one is taken down too
    db.commit()
    assert fetch.hide_old(db, date(2026, 12, 30)) == 1 and rows["page"].status == "hidden"
    assert fetch.hide_old(db, date(2026, 12, 30)) == 0


def test_the_date_in_a_column_of_the_table_is_read(admin, client, monkeypatch):  # noqa: F811
    db = admin["db"]
    monkeypatch.setattr(fetch.clock, "now", lambda now=clock.now(): now.replace(year=2026, month=12, day=30, hour=9))
    monkeypatch.setattr(fetch, "file_days", lambda urls: {})
    row = '<tr><td>1</td><td><a href="{}">Recruitment of Assistant Agriculture Engineer, Advertisement {}</a></td><td>{}</td><td></td></tr>'
    opsc = _source("opsc")
    old_page = "<table>" + row.format("", "A", "") + "</table>"
    assert fetch.read_source(db, opsc, lambda url: old_page)["new"] == 1  # no date yet: waits, and is approved
    first = db.query(ExamNotice).one()
    first.status, first.decided_at = "approved", fetch.clock.now()
    db.commit()
    assert len(client.get("/api/v1/notices/all").json()) == 1

    page = "<table>" + row.format("", "A", "April 6, 2021") + row.format("/b.pdf", "B", "August 19, 2026") + \
        row.format("/c.pdf", "C", "December 20, 2026") + "</table>"
    assert fetch.read_source(db, opsc, lambda url: page)["new"] == 1
    assert first.published_on == date(2021, 4, 6)
    assert client.get("/api/v1/notices/all").json() == [] and client.get("/api/v1/notices").json() == []
    assert fetch.hide_old(db, date(2026, 12, 30)) == 1 and first.status == "hidden"
    waiting = db.query(ExamNotice).filter_by(status="pending").one()
    assert waiting.url.endswith("/c.pdf") and waiting.published_on == date(2026, 12, 20)


def test_the_upload_day_of_files_is_asked_politely(monkeypatch):
    import httpx
    monkeypatch.undo()  # the real function, with a stand-in for the web
    answers = {"/a.pdf": httpx.Response(200, headers={"content-type": "application/pdf", "last-modified": "Wed, 24 Apr 2024 06:00:00 GMT"}),
               "/b": httpx.Response(200, headers={"content-type": "text/html", "last-modified": "Wed, 24 Apr 2024 06:00:00 GMT"}),
               "/c.pdf": httpx.Response(200, headers={"content-type": "application/pdf"})}
    seen = []

    def web(request):
        seen.append((request.method, request.url.path))
        if request.url.path == "/down.pdf":
            raise httpx.ConnectTimeout("slow")
        return answers[request.url.path]
    real = httpx.Client
    monkeypatch.setattr(fetch.httpx, "Client", lambda **k: real(transport=httpx.MockTransport(web)))
    urls = [f"https://x.gov.in{p}" for p in ("/a.pdf", "/b", "/c.pdf", "/down.pdf", "/a.pdf")]
    assert fetch.file_days(urls) == {urls[0]: date(2024, 4, 24)}
    assert seen == [("HEAD", "/a.pdf"), ("HEAD", "/b"), ("HEAD", "/c.pdf"), ("HEAD", "/down.pdf")]


def test_jobs_with_one_name_are_told_apart_and_copies_are_left_out(admin, monkeypatch):  # noqa: F811
    db = admin["db"]
    monkeypatch.setattr(fetch.clock, "now", lambda now=clock.now(): now.replace(year=2026, month=12, day=30, hour=9))
    monkeypatch.setattr(fetch, "file_days", lambda urls: {})
    src = _source("iari")
    monkeypatch.setattr(fetch, "links", lambda source, page: [
        ("Young Professional-II (YP-II)", "https://iari.res.in/files/jobs/YP_II_Plant_Pathology_17122026.pdf"),
        ("Young Professional - II (YP-II)", "https://iari.res.in/files/jobs/YP_II_Fruits_Horticultural_Technology_15122026.pdf"),
        ("Young Professional - II (YP-II)", "http://www.iari.res.in/files/jobs/YP_II_Plant_Pathology_17122026.pdf"),
        ("Junior Research Fellow (JRF)", "https://iari.res.in/files/jobs/JRF_16122026.pdf")])
    fetch.read_source(db, src, lambda url: "")
    titles = _titles(db, "iari")
    assert len(titles) == 3 and titles[2] == "IARI New Delhi: Junior Research Fellow (JRF)"
    assert "· Plant Pathology" in titles[0] and "· Fruits Horticultural Technology" in titles[1]
    fetch.read_source(db, src, lambda url: "")
    assert _titles(db, "iari") == titles


def test_the_department_stands_next_to_the_post():
    title = fetch.full_title(_source("pau"), "Post of Junior Operator (Computer) (Last date for submission 08-01-2027 at 02.00 PM) - RRS Faridkot")
    assert title.endswith("Post of Junior Operator (Computer), RRS Faridkot (Last date for submission 08-01-2027 at 02.00 PM)")
