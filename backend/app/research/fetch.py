"""Find new agriculture papers on arXiv every 14 days, for the Research and development section.

    python -m app.research.fetch         # search if 14 days have passed since the last search
    python -m app.research.fetch --now   # search now

The daily 7:30 job calls `read`, which searches only when the last good search is 14 days old (INTERVAL);
"Search arXiv now" on the admin page searches at once. One request to the arXiv API per search (their terms ask for no more than one request every 3 seconds): the newest
papers whose abstract mentions agriculture, in computer vision, AI, robotics, machine learning and image
processing. New papers are stored as *pending* with a topic guessed from the title; an admin approves them
(Admin -> Research papers), may correct the topic, write a note on why the paper matters and feature it on the
home page. Only the citation and the link are kept, never the abstract.
"""
import html
import re
import sys
from datetime import date, timedelta
from typing import Callable

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.models import NoticeSource, ResearchPaper

API = "https://export.arxiv.org/api/query"
QUERY = ("abs:agricultur* AND (cat:cs.CV OR cat:cs.AI OR cat:cs.RO OR cat:cs.LG OR cat:eess.IV)")
MAX_RESULTS = 60  # two weeks of new agriculture papers in these categories
INTERVAL = timedelta(days=14)
USER_AGENT = "AgriEnggTests-ResearchReader/1.0 (+https://agriengg-tests.in; once a day)"
HEALTH_CODE = "research-arxiv"
NAME = "arXiv (agriculture papers in AI, vision and robotics)"

TOPIC_WORDS = [  # first match wins; matched against the title
    ("Vision-language and AI models", r"vision.language|language model|\bLLMs?\b|\bVLMs?\b|multimodal|foundation model|GPT|chat"),
    ("Satellite and remote sensing", r"satellite|remote sensing|sentinel|landsat|\bUAV|drone|aerial|hyperspectral|multispectral|earth observation"),
    ("Farm machinery and robotics", r"tractor|robot|harvester|machinery|farm machine|autonomous|navigation|sprayer|"
                                    r"swath|implement|fuel|soft robotic"),
    ("Irrigation and water management", r"irrigat|evapotranspir|water (use|stress|management)|crop water|drainage|water.table"),
    ("Soil and water conservation", r"\bsoil\b|erosion|runoff|watershed|land degradation"),
    ("Reviews and surveys", r"\bsurvey\b|\breview\b"),
    ("Computer vision", r"image|vision|visual|video|detect|segment|classif|recogni|YOLO|CNN|transformer|disease|"
                        r"lidar|rgb|plant"),
]


def guess_topic(title: str) -> str:
    for topic, words in TOPIC_WORDS:
        if re.search(words, title, re.I):
            return topic
    return "Other"


def _text(entry: str, tag: str) -> str:
    m = re.search(fr"<{tag}[^>]*>(.*?)</{tag}>", entry, re.S)
    return html.unescape(re.sub(r"\s+", " ", m.group(1))).strip() if m else ""


def parse(feed: str) -> list[dict]:
    """arXiv Atom feed -> [{title, authors, venue, year, url, published_on}]."""
    out = []
    for entry in re.findall(r"<entry>(.*?)</entry>", feed, re.S):
        url = _text(entry, "id")
        if "arxiv.org/abs/" not in url:
            continue
        url = re.sub(r"v\d+$", "", url.replace("http://", "https://"))  # the abstract page, latest version
        names = [html.unescape(n.strip()) for n in re.findall(r"<name>(.*?)</name>", entry)]
        authors = ", ".join(names[:3]) + (" et al." if len(names) > 3 else "")
        journal = re.search(r"<arxiv:journal_ref[^>]*>(.*?)</arxiv:journal_ref>", entry, re.S)
        published = _text(entry, "published")[:10]
        try:
            day = date.fromisoformat(published)
        except ValueError:
            day = None
        out.append({"title": _text(entry, "title")[:500], "authors": authors[:500] or "Unknown",
                    "venue": html.unescape(journal.group(1).strip())[:300] if journal else "arXiv preprint",
                    "year": day.year if day else clock.now().year, "url": url[:1000], "published_on": day})
    return out


def download(_: str = "") -> str:
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=60, follow_redirects=True) as client:
        r = client.get(API, params={"search_query": QUERY, "sortBy": "submittedDate", "sortOrder": "descending",
                                    "max_results": MAX_RESULTS})
        r.raise_for_status()
        return r.text


def read(db: Session, fetch: Callable[[str], str] = download, force: bool = False) -> dict:
    state = db.get(NoticeSource, HEALTH_CODE) or NoticeSource(code=HEALTH_CODE)
    db.add(state)
    now = clock.now()
    if not force and state.last_ok_at is not None and now - clock.aware(state.last_ok_at) < INTERVAL:
        due = (clock.aware(state.last_ok_at) + INTERVAL).date()
        return {"source": "arxiv", "skipped": f"next search on {due.isoformat()}"}
    state.last_run_at = now
    try:
        found = parse(fetch(API))
    except Exception as exc:  # network or HTTP errors: recorded for the admin page
        state.last_error, state.last_new = f"{type(exc).__name__}: {exc}"[:500], 0
        db.commit()
        return {"source": "arxiv", "error": state.last_error}
    known = set(db.scalars(select(ResearchPaper.url)))
    new = 0
    for p in found:
        if p["url"] in known:
            continue
        known.add(p["url"])
        db.add(ResearchPaper(source="arxiv", topic=guess_topic(p["title"]), status="pending", found_at=now, **p))
        new += 1
    state.last_ok_at, state.last_found, state.last_new, state.last_error = now, len(found), new, None
    db.commit()
    return {"source": "arxiv", "found": len(found), "new": new}


if __name__ == "__main__":
    from app.core.db import SessionLocal
    with SessionLocal() as session:
        result = read(session, force="--now" in sys.argv)
    print(result)
    sys.exit(1 if "error" in result else 0)
