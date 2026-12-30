"""The weekly website check: how links are read and judged, and what the report says. No network."""
import httpx

from tools import sitecheck
from tools.sitecheck import judge_outside, page_links, result, summary


def test_links_of_a_page():
    page = '''<a class="x" href="/help?a=1&amp;b=2#top">Help</a> <a href="https://example.com/x">x</a>
              <a href="mailto:a@example.com">mail</a> <a href="tel:100">call</a> <a href="#here">here</a>'''
    assert page_links("https://agriengg-tests.in/about", page) == {
        "https://agriengg-tests.in/help?a=1&b=2", "https://example.com/x", "https://agriengg-tests.in/about"}


def test_other_websites_that_refuse_readers_are_not_called_broken():
    assert judge_outside(httpx.Response(200))[0] is True
    assert judge_outside(httpx.Response(404))[0] is False
    assert judge_outside(httpx.Response(403))[0] is None
    assert judge_outside("no answer (ConnectTimeout)")[0] is None


def test_live_check_reports_a_broken_link(monkeypatch):
    site = sitecheck.SITE

    def answer(request):
        path = request.url.path
        if request.url.host != "agriengg-tests.in":
            return httpx.Response(200)
        if path == "/sitemap.xml":
            return httpx.Response(200, text=f"<loc>{site}/about</loc><loc>{site}/copy</loc>" + 2 * f"<loc>{site}/twice</loc>")
        if path == "/copy":  # says that it is a copy of the home page
            return httpx.Response(200, headers={"content-type": "text/html"}, text=f'<link rel="canonical" href="{site}"/>')
        if path == "/twice":
            return httpx.Response(200, headers={"content-type": "text/html"}, text=f'<link rel="canonical" href="{site}/twice"/>')
        if path == "/about":
            return httpx.Response(200, headers={"content-type": "text/html"},
                                  text=f'<link rel="canonical" href="{site}/about"/><a href="/gone">x</a><link href="/_next/static/a.css"><a href="/student/tests">mine</a>')
        if path.startswith("/api/v1/admin/"):
            return httpx.Response(401)
        return httpx.Response(404 if path in ("/gone", "/_next/static/a.css") else 200)

    real = httpx.Client
    monkeypatch.setattr(sitecheck.httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(answer), **kw))
    rows = sitecheck.check_links(set())
    assert {r["name"]: r["detail"] for r in rows if r["ok"] is False} == {
        "/copy tells Google its own address": f"it says {site}",
        "/twice": "two pages have the same address, so only one opens",
        "/gone": "error 404, link on /about", "/_next/static/a.css": "error 404"}
    assert not any(r["name"] == "/student/tests" for r in rows)  # needs a login: checked on the private copy


def test_report_in_plain_words():
    good = result("Live links", "/", True)
    subject, text = summary([good], 1.2)
    assert subject == "Weekly website check: everything works" and "1 checks passed, 0 failed" in text
    subject, text = summary([good, result("Live links", "/x", False, "error 404"),
                             result("Links to other websites", "https://doi.org/1", None, "answered 403")], 1.2)
    assert "1 problem(s)" in subject and "- Live links: /x: error 404" in text and "1 of 2 passed" in text and "doi.org" in text
