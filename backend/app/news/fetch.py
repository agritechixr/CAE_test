"""Read agriculture news headlines from a few websites, once a day, for the Current Affairs page.

    python -m app.news.fetch        # read every source now and print what was found

New headlines are stored as *pending*; an admin approves them (Admin -> Current affairs), may write a one-line
summary in our own words, and only then are they shown. Only the headline and the link are kept, never the
article text. PIB and the Department of Agriculture's site cannot be read this way (PIB refuses automated
readers; the department's pages are built with JavaScript): add their items by hand on the admin page.

Be polite to the websites: one request per source per run, a clear user agent, a short timeout.
"""
import re
import sys
from typing import Callable
from urllib.parse import urlparse

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.models import NewsItem, NoticeSource
from app.notices.fetch import MAX_BYTES, Source, links, notice_date

USER_AGENT = "AgriEnggTests-NewsReader/1.0 (+https://agriengg-tests.in; once a day)"
HEALTH_PREFIX = "news-"  # the read state is kept with the notice readers' (notice_sources), as news-<code>


def _icar(title: str, url: str) -> bool:
    """ICAR news stories: /en/<a-long-slug>; menu pages have short slugs, /en/node/ pages are adverts."""
    p = urlparse(url)
    slug = p.path.removeprefix("/en/")
    return (p.netloc.endswith("icar.org.in") and p.path.startswith("/en/") and "/" not in slug
            and slug.count("-") >= 6 and len(title) >= 30)


def _fao(title: str, url: str) -> bool:
    return urlparse(url).netloc == "www.fao.org" and "/newsroom/detail/" in url and len(title) >= 25


def _dte(title: str, url: str) -> bool:
    p = urlparse(url)
    return p.netloc.endswith("downtoearth.org.in") and p.path.split("/")[1:2] in (["agriculture"], ["food"]) \
        and len(title) >= 25


SOURCES = [
    Source("icar", "ICAR news (icar.org.in)", "https://icar.org.in/", None, keep=_icar),
    Source("fao", "FAO newsroom (fao.org)", "https://www.fao.org/newsroom/en", None, keep=_fao),
    Source("dte", "Down To Earth, agriculture (headlines only)", "https://www.downtoearth.org.in/rss/agriculture",
           None, keep=_dte),
]
NAMES = {s.code: s.name for s in SOURCES} | {"manual": "Added by hand"}


def download(url: str) -> str:
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=30, follow_redirects=True) as client:
        r = client.get(url)
        r.raise_for_status()
        return r.content[:MAX_BYTES].decode(r.encoding or "utf-8", errors="replace")


def read_source(db: Session, source: Source, fetch: Callable[[str], str] = download) -> dict:
    code = HEALTH_PREFIX + source.code
    state = db.get(NoticeSource, code) or NoticeSource(code=code)
    db.add(state)
    now = clock.now()
    state.last_run_at = now
    try:
        found = links(source, fetch(source.url))
    except Exception as exc:  # network or HTTP errors: recorded for the admin page, the other sources go on
        state.last_error = f"{type(exc).__name__}: {exc}"[:500]
        state.last_new = 0
        db.commit()
        return {"source": source.code, "error": state.last_error}
    known = set(db.scalars(select(NewsItem.url).where(NewsItem.source == source.code)))
    new = 0
    for title, url in found:
        if url in known:
            continue
        day = notice_date(url, title) or now.date()
        db.add(NewsItem(source=source.code, title=re.sub(r"\s+", " ", title).strip(), url=url, status="pending",
                        news_date=min(day, now.date()), found_at=now))
        new += 1
    state.last_ok_at, state.last_found, state.last_new, state.last_error = now, len(found), new, None
    db.commit()
    return {"source": source.code, "found": len(found), "new": new}


def read_all(db: Session, fetch: Callable[[str], str] = download) -> list[dict]:
    return [read_source(db, s, fetch) for s in SOURCES]


if __name__ == "__main__":
    from app.core.db import SessionLocal
    with SessionLocal() as session:
        results = read_all(session)
    for r in results:
        print(r)
    sys.exit(1 if all("error" in r for r in results) else 0)
