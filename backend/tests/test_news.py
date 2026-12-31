"""Current affairs: agriculture headlines read once a day, shown by month only after an admin approves them."""
from datetime import date, timedelta
from email.utils import format_datetime

from app.core import clock
from app.models import NewsItem
from app.news import fetch, issues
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
    assert {r["source"]: r.get("new") for r in fetch.read_all(db, fake)} == {
        "icar": 1, "fao": None, "dte": 1, "hindu": None, "bline": None, "rural": None, "iwmi": None}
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


def feed(*items):
    return '<?xml version="1.0"?><rss version="2.0"><channel>' + "".join(
        f"<item><title>{t}</title><link>{u}</link><pubDate>{format_datetime(clock.now() - timedelta(days=d))}</pubDate></item>"
        for t, u, d in items) + "</channel></rss>"


def source(code):
    return next(s for s in fetch.SOURCES if s.code == code)


def test_feed_keeps_recent_farm_headlines():
    today = clock.now().date()
    base = "https://eng.ruralvoice.in"
    page = feed(
        ("Rabi 2026&amp;#45;27 crop registration begins in the state", f"{base}/state/a.html", 2),
        ("<![CDATA[Wheat sowing trails last year across the country]]>", f"<![CDATA[{base}/national/b.html]]>", 0),
        ("Tensions rise between two countries over an island", f"{base}/international/c.html", 0),
        ("New maize seed breakthrough reported by scientists", f"{base}/international/d.html", 1),
        ("Why farmers should think again about sugarcane", f"{base}/opinion/e.html", 0),
        ("An old story about farming that nobody needs now", f"{base}/national/f.html", 9),
        ("A headline about farms that links somewhere else", "https://example.com/g.html", 0))
    assert fetch.feed_items(source("rural"), page, today) == [
        ("Wheat sowing trails last year across the country", f"{base}/national/b.html", today),
        ("New maize seed breakthrough reported by scientists", f"{base}/international/d.html", today - timedelta(days=1)),
        ("Rabi 2026-27 crop registration begins in the state", f"{base}/state/a.html", today - timedelta(days=2))]


def test_feed_is_capped_and_an_error_page_is_reported(admin):  # noqa: F811
    db = admin["db"]
    page = feed(*[(f"Farm headline number {i} of the day", f"https://www.thehindu.com/news/{i}.ece", 0) for i in range(40)])
    assert fetch.read_source(db, source("hindu"), lambda _: page)["new"] == fetch.FEED_MAX
    assert fetch.read_source(db, source("hindu"), lambda _: page)["new"] == 0
    assert "not an RSS feed" in fetch.read_source(db, source("hindu"), lambda _: "<html>blocked</html>")["error"]


def test_issues_hold_approved_news_and_come_out_when_their_days_are_over(admin, client, monkeypatch):  # noqa: F811
    db = admin["db"]
    def add(day, n, status="approved"):
        for i in range(n):
            db.add(NewsItem(source="manual", title=f"Farm news {day} {status} {i}", url=f"https://example.com/{day}/{status}/{i}",
                            status=status, news_date=date.fromisoformat(day), found_at=clock.now()))
    add("2026-11-30", 2)   # a Monday: with 1 December it is one week, but two months
    add("2026-12-01", 3)
    add("2026-12-01", 4, "pending")
    add("2026-12-30", 6)
    add("2027-01-05", 1)   # a date still to come
    db.commit()

    monkeypatch.setattr("app.api.v1.news.today", lambda: date(2026, 12, 31))
    out = client.get("/api/v1/current-affairs/issues").json()
    assert [(i["first"], i["count"]) for i in out["daily"]] == [("2026-12-30", 6), ("2026-12-01", 3), ("2026-11-30", 2)]
    assert out["weekly"] == [{"first": "2026-11-30", "last": "2026-12-06", "count": 5}]  # the week of the 30th still runs
    assert out["monthly"] == []  # November has too few, December is not over
    assert client.get("/api/v1/current-affairs/issues/monthly").status_code == 404
    week = client.get("/api/v1/current-affairs/issues/weekly").json()
    assert len(week["items"]) == 5 and week["others"] == [] and not any("pending" in i["title"] for i in week["items"])
    day = client.get("/api/v1/current-affairs/issues/daily", params={"first": "2026-12-01"}).json()
    assert day["count"] == 3 and [o["first"] for o in day["others"]] == ["2026-12-30", "2026-11-30"]
    assert client.get("/api/v1/current-affairs/issues/yearly").status_code == 422

    monkeypatch.setattr("app.api.v1.news.today", lambda: date(2027, 1, 1))
    assert client.get("/api/v1/current-affairs/issues/monthly").json()["last"] == "2026-12-31"
    assert issues.span("monthly", date(2027, 2, 14)) == (date(2027, 2, 1), date(2027, 2, 28))
