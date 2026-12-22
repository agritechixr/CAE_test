"""Current affairs: agriculture headlines read once a day, shown by month only after an admin approves them."""
from app.news import fetch
from tests.test_questions import admin  # noqa: F401  (fixture)

ICAR_PAGE = """<a href="/en/about-us">About us</a>
<a href="/en/list-members-governing-body">Members of The Governing Body of The ICAR</a>
<a href="/en/node/26356">Advertisement for 03 posts of Hindi translator at ICAR headquarters</a>
<a href="/en/icar-iari-releases-new-heat-tolerant-wheat-variety-for-late-sown-conditions">
  ICAR-IARI Releases New Heat-Tolerant Wheat Variety for Late-Sown Conditions</a>
<a href="/en/icar-iari-releases-new-heat-tolerant-wheat-variety-for-late-sown-conditions">
  ICAR-IARI Releases New Heat-Tolerant Wheat Variety for Late-Sown Conditions</a>"""
DTE_PAGE = """<a href="https://www.downtoearth.org.in/agriculture/rabi-sowing-falls-behind-last-year-wheat-hit">
  Rabi sowing falls behind last year, wheat hit</a>
<a href="https://www.downtoearth.org.in/health/some-health-story-not-about-farming">A health story that is not about farming</a>"""


def fake(url):
    if "icar" in url:
        return ICAR_PAGE
    if "downtoearth" in url:
        return DTE_PAGE
    raise RuntimeError("offline")


def test_news_waits_for_approval_then_shows_by_month(admin, client):  # noqa: F811
    db, c = admin["db"], admin["client"]
    assert {r["source"]: r.get("new") for r in fetch.read_all(db, fake)} == {"icar": 1, "fao": None, "dte": 1}
    assert {r["source"]: r.get("new") for r in fetch.read_all(db, fake)}["icar"] == 0  # no duplicates

    page = c.get("/api/v1/admin/current-affairs").json()
    assert page["counts"] == {"pending": 2, "approved": 0, "hidden": 0}
    health = {s["code"]: s["warning"] for s in page["sources"]}
    assert health["icar"] is None and "failed" in health["fao"]
    wheat = next(n for n in page["items"] if "Wheat" in n["title"])
    assert wheat["source_name"].startswith("ICAR") and wheat["summary"] is None

    assert client.get("/api/v1/current-affairs").json() == {"month": None, "months": [], "items": []}
    r = c.patch(f"/api/v1/admin/current-affairs/{wheat['id']}",
                json={"status": "approved", "summary": "A wheat variety for late sowing that tolerates heat.",
                      "category": "Research and new varieties", "news_date": "2026-12-10"})
    assert r.status_code == 200
    assert c.patch(f"/api/v1/admin/current-affairs/{wheat['id']}", json={"category": "Gossip"}).status_code == 422

    # PIB release typed in by hand: shown at once
    r = c.post("/api/v1/admin/current-affairs", json={
        "title": "Cabinet approves MSP for rabi crops", "url": "https://pib.gov.in/x", "summary": "MSP of wheat raised.",
        "category": "Schemes and policy", "news_date": "2026-11-05"})
    assert r.status_code == 201 and r.json()["status"] == "approved"

    latest = client.get("/api/v1/current-affairs").json()
    assert latest["month"] == "2026-12" and [m["month"] for m in latest["months"]] == ["2026-12", "2026-11"]
    assert [i["summary"] for i in latest["items"]] == ["A wheat variety for late sowing that tolerates heat."]
    nov = client.get("/api/v1/current-affairs", params={"month": "2026-11"}).json()
    assert [i["source_name"] for i in nov["items"]] == ["Added by hand"]
    assert client.get("/api/v1/current-affairs", params={"month": "26-11"}).status_code == 422
    latest = client.get("/api/v1/current-affairs/latest").json()
    assert [i["news_date"] for i in latest] == ["2026-12-10", "2026-11-05"]  # newest first, approved only
    assert len(client.get("/api/v1/current-affairs/latest", params={"limit": 1}).json()) == 1
