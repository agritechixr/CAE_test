"""Read exam notifications from official websites, once a day.

    python -m app.notices.fetch        # read every source now and print what was found

Each source is one official page whose notice links appear in its HTML. New links are stored as *pending*:
an admin approves them (Admin -> Notifications) before they appear on the home page. A notice is marked
`relevant` when its title mentions agriculture (AGRI below), or when every notice of that source concerns
our students (GATE). Pages that build their notice lists with JavaScript (UPPSC, RPSC, CWC, NTA) cannot be
read this way: add their notices by hand on the admin page.

Be polite to the websites: one request per source per run, a clear user agent, a short timeout.
"""
import hashlib
import html
import re
import sys
from dataclasses import dataclass
from datetime import date
from typing import Callable
from urllib.parse import urljoin

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.models import ExamNotice, NoticeSource

USER_AGENT = "AgriEnggTests-NoticeReader/1.0 (+https://agriengg-tests.in; once a day)"
MAX_BYTES = 3_000_000
AGRI = re.compile(
    r"agricultur|agri\b|कृषि|krishi|horticultur|उद्यान|soil|मृदा|irrigation|सिंचाई|warehous|भंडार|ICAR|"
    r"assistant engineer|सहायक अभियंता|plant protection|पौधा संरक्षण", re.I)
LINK = re.compile(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
DATE = re.compile(r"(20\d{2})[-_]?(\d{2})[-_]?(\d{2})")


COMMENT = re.compile(r"<!--.*?-->", re.S)
TICKER = re.compile(r'<span class="ticker-item">(.*?)</span>\s*(?=<span class="ticker-sep"|</div>)', re.S | re.I)


@dataclass(frozen=True)
class Source:
    code: str
    name: str
    url: str
    exam_code: str | None
    keep: Callable[[str, str], bool] = lambda title, url: True  # (title, absolute url) -> is this a notice link?
    all_relevant: bool = False
    ticker: bool = False  # notices are the items of a news ticker (text with a link), not plain links


def ticker_items(page: str) -> list[tuple[str, str]]:
    """GATE-style news ticker: each item is a sentence with a link in it."""
    out = []
    for block in TICKER.findall(page):
        hrefs = re.findall(r'href="([^"]+)"', block)
        out.append((re.sub(r"\s+New$", "", clean(block)), hrefs[0] if hrefs else ""))  # drop the "New" badge
    return out


SOURCES = [
    Source("bpsc", "BPSC (bpsc.bihar.gov.in)", "https://bpsc.bihar.gov.in/", "BPSC_AE",
           keep=lambda t, u: "/wp-content/uploads/" in u and len(t) >= 25),
    # The GATE site moves to the organising IIT every year: update this address when GATE 2028's site opens.
    # Its announcements are the news ticker at the top of the home page.
    Source("gate", "GATE 2027 (gate2027.iitm.ac.in)", "https://gate2027.iitm.ac.in/", "GATE_AG",
           keep=lambda t, u: len(t) >= 20, all_relevant=True, ticker=True),
]


def clean(text: str) -> str:
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))).strip()


def notice_date(*texts: str) -> date | None:
    for text in texts:
        for y, m, d in DATE.findall(text):
            try:
                found = date(int(y), int(m), int(d))
            except ValueError:
                continue
            if 2015 <= found.year <= clock.now().year + 1:
                return found
    return None


def links(source: Source, page: str) -> list[tuple[str, str]]:
    """The notice links of a page: (title, absolute url), first occurrence of each url."""
    page = COMMENT.sub("", page)  # notices taken off the page are often only commented out
    raw = ticker_items(page) if source.ticker else [(clean(text), href) for href, text in LINK.findall(page)]
    out, seen = [], set()
    for title, href in raw:
        url = urljoin(source.url, html.unescape(href.strip())) if href else source.url
        if source.ticker and url.startswith("http"):  # several ticker items can point at one page: one per text
            url = f"{url.split('#')[0]}#notice-{hashlib.sha1(title.encode()).hexdigest()[:8]}"
        if not url.startswith("http") or url in seen or not source.keep(title, url):
            continue
        seen.add(url)
        out.append((title[:500], url[:1000]))
    return out


def download(url: str) -> str:
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=30, follow_redirects=True) as client:
        r = client.get(url)
        r.raise_for_status()
        return r.content[:MAX_BYTES].decode(r.encoding or "utf-8", errors="replace")


def read_source(db: Session, source: Source, fetch: Callable[[str], str] = download) -> dict:
    state = db.get(NoticeSource, source.code) or NoticeSource(code=source.code)
    db.add(state)
    now = clock.now()
    state.last_run_at = now
    try:
        found = links(source, fetch(source.url))
    except Exception as exc:  # network errors, HTTP errors: recorded for the admin page, the other sources go on
        state.last_error = f"{type(exc).__name__}: {exc}"[:500]
        state.last_new = 0
        db.commit()
        return {"source": source.code, "error": state.last_error}
    known = set(db.scalars(select(ExamNotice.url).where(ExamNotice.source == source.code)))
    new = 0
    for title, url in found:
        if url in known:
            continue
        db.add(ExamNotice(source=source.code, exam_code=source.exam_code, title=title, url=url, status="pending",
                          relevant=source.all_relevant or bool(AGRI.search(title)),
                          published_on=notice_date(url, title), found_at=now))
        new += 1
    state.last_ok_at, state.last_found, state.last_new, state.last_error = now, len(found), new, None
    db.commit()
    return {"source": source.code, "found": len(found), "new": new}


def read_all(db: Session, fetch: Callable[[str], str] = download) -> list[dict]:
    return [read_source(db, s, fetch) for s in SOURCES]


if __name__ == "__main__":
    from app.core.db import SessionLocal
    from app.news import fetch as news  # the daily job also reads the agriculture news for Current affairs
    with SessionLocal() as session:
        results = read_all(session)
        news_results = news.read_all(session)
        from app.research import fetch as research  # ... and new agriculture papers on arXiv
        news_results.append(research.read(session))
    for r in results + news_results:
        print(r)
    sys.exit(1 if all("error" in r for r in results) else 0)
