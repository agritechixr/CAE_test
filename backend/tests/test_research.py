"""Research papers: found on arXiv once a day, shown only after an admin approves them; featured ones on the home page."""
from app.research import fetch
from tests.test_questions import admin  # noqa: F401  (fixture)

FEED = """<feed><entry><id>http://arxiv.org/abs/2601.00001v2</id><published>2026-01-05T10:00:00Z</published>
<title>A Vision-Language Model for Crop
 Disease Diagnosis</title><author><name>A. One</name></author><author><name>B. Two</name></author>
<author><name>C. Three</name></author><author><name>D. Four</name></author>
<arxiv:journal_ref>Computers and Electronics in Agriculture 2026</arxiv:journal_ref></entry>
<entry><id>http://arxiv.org/abs/2601.00002v1</id><published>2026-01-06T10:00:00Z</published>
<title>Path tracking of an autonomous tractor</title><author><name>E. Five</name></author></entry></feed>"""


def test_papers_wait_for_approval_and_featured_ones_reach_the_home_page(admin, client):  # noqa: F811
    db, c = admin["db"], admin["client"]
    assert fetch.read(db, lambda _: FEED) == {"source": "arxiv", "found": 2, "new": 2}
    assert "skipped" in fetch.read(db, lambda _: FEED)  # the daily job waits 14 days between searches
    assert fetch.read(db, lambda _: FEED, force=True)["new"] == 0  # no duplicates
    page = c.get("/api/v1/admin/research").json()
    assert page["counts"] == {"pending": 2, "approved": 0, "hidden": 0} and page["sources"][0]["warning"] is None
    vlm = next(p for p in page["items"] if "Vision" in p["title"])
    tractor = next(p for p in page["items"] if "tractor" in p["title"])
    assert vlm["title"] == "A Vision-Language Model for Crop Disease Diagnosis"
    assert vlm["authors"] == "A. One, B. Two, C. Three et al." and vlm["url"] == "https://arxiv.org/abs/2601.00001"
    assert vlm["topic"] == "Vision-language and AI models" and vlm["venue"].startswith("Computers and Electronics")
    assert tractor["topic"] == "Farm machinery and robotics" and tractor["venue"] == "arXiv preprint"

    assert client.get("/api/v1/research").json() == {"topics": [], "items": []}
    assert c.patch(f"/api/v1/admin/research/{tractor['id']}", json={"status": "approved"}).status_code == 200
    assert c.patch(f"/api/v1/admin/research/{vlm['id']}", json={
        "status": "approved", "featured": True, "summary": "Diagnoses crop diseases from photos and answers questions."
    }).status_code == 200
    assert c.patch(f"/api/v1/admin/research/{vlm['id']}", json={"topic": "Astrology"}).status_code == 422
    r = c.post("/api/v1/admin/research", json={
        "title": "Crop evapotranspiration: guidelines for computing crop water requirements", "authors": "R.G. Allen et al.",
        "venue": "FAO Irrigation and Drainage Paper 56", "year": 1998, "url": "https://www.fao.org/4/x0490e/x0490e00.htm",
        "topic": "Irrigation and water management"})
    assert r.status_code == 201 and r.json()["status"] == "approved"

    home = client.get("/api/v1/research/featured", params={"limit": 2}).json()
    assert [p["featured"] for p in home] == [True, False] and home[0]["summary"].startswith("Diagnoses")
    all_ = client.get("/api/v1/research").json()
    assert len(all_["items"]) == 3 and {t["topic"] for t in all_["topics"]} == {
        "Vision-language and AI models", "Farm machinery and robotics", "Irrigation and water management"}
    assert [p["year"] for p in client.get("/api/v1/research", params={"topic": "Irrigation and water management"}).json()["items"]] == [1998]


def test_curated_papers_load_once(admin, client):  # noqa: F811
    from app.research import curated
    db = admin["db"]
    n = curated.load(db)
    assert n == len(curated.PAPERS) and curated.load(db) == 0
    home = client.get("/api/v1/research/featured").json()
    assert len(home) == 6 and all(p["featured"] and p["summary"] for p in home)
    assert len({p["topic"] for p in home}) == 6  # one per topic
