"""Read exam notifications from official websites, once a day.

    python -m app.notices.fetch        # read every source now and print what was found

Each source is one official page whose notice links appear in its HTML. New links are stored as *pending*:
an admin approves them (Admin -> Notifications) before they appear on the home page. A notice is marked
`relevant` when its title mentions agriculture (AGRI below), or when every notice of that source concerns
our students (GATE, agricultural engineering institutes). The websites and their filters are in sources.py;
pages that build their notice lists with JavaScript cannot be read: add their notices by hand on the admin page.

Nothing older than one month is kept: by the date in the title or address, else the date in the notice's row of the
page, else the day the file was uploaded (asked from the website). A notice with no date at all waits for the admin,
marked "no date". Every run also takes down notices that have become too old, approved ones too (`hide_old`).

Be polite to the websites: one request per source per run (and a short one for each new file without a date), a clear
user agent, a short timeout.
"""
import hashlib
import html
import re
import ssl
import sys
import calendar
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from email.utils import parsedate_to_datetime
from typing import Callable
from urllib.parse import unquote, urljoin, urlsplit

import httpx
import truststore
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.models import ExamNotice, NoticeSource
from app.notices.sources import AGRI, SOURCES, Source

USER_AGENT = "AgriEnggTests-NoticeReader/1.0 (+https://agriengg-tests.in; once a day)"
MAX_BYTES = 3_000_000
LINK = re.compile(r"""<a\b[^>]*?href=(?:"([^"]*)"|'([^']*)')[^>]*>(.*?)</a>""", re.S | re.I)
ROW = re.compile(r"<(tr|li)\b[^>]*>(.*?)</\1>", re.S | re.I)
OLD_AFTER = timedelta(days=30)  # a notice older than this is left out, whatever the website
CLOSED_AFTER = timedelta(days=10)  # ... and for vacancies: an interview or last date this long past is over
FIRST_UNDATED = 3  # first read of a page: this many notices without a date wait for approval, the rest are old ones
READERS = 12  # websites read at the same time (always one request to each)
DATE = re.compile(r"(20\d{2})[-_]?(\d{2})[-_]?(\d{2})")


COMMENT = re.compile(r"<!--.*?-->", re.S)
TICKER = re.compile(r'<span class="ticker-item">(.*?)</span>\s*(?=<span class="ticker-sep"|</div>)', re.S | re.I)


def ticker_items(page: str) -> list[tuple[str, str]]:
    """GATE-style news ticker: each item is a sentence with a link in it."""
    out = []
    for block in TICKER.findall(page):
        hrefs = re.findall(r'href="([^"]+)"', block)
        out.append((re.sub(r"\s+New$", "", clean(block)), hrefs[0] if hrefs else ""))  # drop the "New" badge
    return out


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


def anchors(page: str) -> list[tuple[str, str]]:
    return [(clean(text), a or b) for a, b, text in LINK.findall(page)]


def row_items(page: str) -> list[tuple[str, str]]:
    """Tables and lists whose links say only "Download" or "View": the title is the text of the whole row."""
    out, used = [], set()
    for _tag, row in ROW.findall(page):
        inside = [(t, "" if h.strip().lower().startswith(("#", "javascript")) else h.strip()) for t, h in anchors(row)]
        inside.sort(key=lambda a: not a[1])  # a real address first; a script button gives none
        if not inside or len(inside) > 6 or any(len(t) >= 25 for t, _ in inside):
            continue  # a menu, or the links have titles of their own
        title = re.sub(r"^\d+[.)]?\s+", "", clean(row))
        if 20 <= len(title) <= 600 and (inside[0][1] or title) not in used:
            used.add(inside[0][1] or title)
            out.append((title, inside[0][1]))
    return out


MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
DMY = re.compile(r"(?<!\d)(\d{1,2})[./-](\d{1,2})[./-](20\d{2}|\d{2})(?!\d)")
D_MONTH_Y = re.compile(r"(\d{1,2})(?:st|nd|rd|th)?[\s,./-]+([A-Za-z]{3})[a-z]*\.?[\s,./-]+(20\d{2})")
MONTH_D_Y = re.compile(r"\b([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d{2})")
URL_DMY = re.compile(r"(?<!\d)([0-3]\d)[-_.]?([01]\d)[-_.]?(20\d{2})(?!\d)")
FOLDER = re.compile(r"/(20\d{2})[/-](0[1-9]|1[0-2])/")
YEAR = re.compile(r"(?<!\d)(20[12]\d)(?!\d)")


def written_days(text: str) -> list[date]:
    """Every full date written in a text: 24/12/2026, 24 Dec 2026, December 24, 2026."""
    found = []
    parts = [(y, m, d) for d, m, y in DMY.findall(text)]
    parts += [(y, MONTHS.get(m.lower(), 0), d) for d, m, y in D_MONTH_Y.findall(text)]
    parts += [(y, MONTHS.get(m.lower(), 0), d) for m, d, y in MONTH_D_Y.findall(text)]
    for y, m, d in parts:
        try:
            found.append(date(int(y) if int(y) > 99 else 2000 + int(y), int(m), int(d)))
        except ValueError:
            pass
    return found


def is_old(title: str, url: str, today: date, after: timedelta = OLD_AFTER) -> bool | None:
    """Is the newest date in the title or address long past? None: there is no date to tell."""
    found = written_days(title)

    def add(y: int, m: int, d: int) -> None:
        try:
            found.append(date(y, m, d))
        except ValueError:
            pass

    if not found:
        for y, m, d in DATE.findall(url):
            add(int(y), int(m), int(d))
        for d, m, y in URL_DMY.findall(url):
            add(int(y), int(m), int(d))
        after = OLD_AFTER  # a date in the address is the upload, not the interview
        for y, m in FOLDER.findall(url):
            if 1 <= int(m) <= 12:
                add(int(y), int(m), calendar.monthrange(int(y), int(m))[1])
    found = [f for f in found if f.year <= today.year + 1]
    if found:
        return max(found) < today - after
    years = [int(y) for y in YEAR.findall(title)] or [int(y) for y in YEAR.findall(url)]
    return True if years and max(years) < (today - after).year else None


TRIM = re.compile(
    r"^(new\b[\s!:]*)+|[\s(]*\b(open (the advertisement|pdf)|view( file)?|download|go to link|active view)\b[\s\d.,()]*([KM]B\b\s*\)?)?\s*$|"
    r"\s*\(\s*(फ़ाइल साइज़|file size)[^)]*\)\s*(नया)?\s*$|\s*\(?[\d.]+\s*\)?\s*[KM]B\)?\s*$", re.I)


# "Post of X (Last date … 11.00 AM) - RRS Faridkot": the department goes next to the post, where it is seen
PLACE_LAST = re.compile(r"^(.{5,150}?)\s*(\(last date\b.*\))\s*-\s*([^()]{3,90})$", re.I | re.S)
FILE_NOISE = set("""a an and at ad adt adv advt advertisement advertiesement application by corrected dated doc docx download files final
    for form in interview job jobs new notice notification of on pdf position positions post posts recruit recruitment scan
    the to uploads vacancy walk website yp ypi ypii young professional i ii iii""".split())


def same_name(title: str) -> str:
    """The title without spaces, signs and what `tell_apart` added: two notices with this in common look the same."""
    return re.sub(r"[\W_]+", "", title.split(" · ")[0]).lower()


def same_address(url: str) -> str:
    """One page can be linked as http or https, with or without www."""
    return re.sub(r"^https?://(www\.)?", "", unquote(url)).rstrip("/")


def tell_apart(title: str, url: str, day: date | None) -> str:
    """Institutes give different jobs one name ("Young Professional-II"): add the words of the file's name, which often
    hold the division, and the day."""
    stem = re.sub(r"\.\w{2,5}$", "", unquote(urlsplit(url).path).rstrip("/").rsplit("/", 1)[-1])
    have = set(re.findall(r"\w+", title.lower()))
    words = [w for w in re.split(r"[\W_]+", stem) if re.fullmatch(r"[^\W\d]{2,}", w)
             and w.lower() not in FILE_NOISE and w.lower() not in have]
    more = ", ".join(x for x in (" ".join(words)[:60], f"{day.day} {day:%b %Y}" if day else "") if x)
    return f"{title.split(' · ')[0][:420]} · {more}" if more else title


def full_title(source: Source, title: str) -> str:
    """The notice's words without "Download 2 MB", after the name of the institute or commission."""
    for _ in range(3):
        title = TRIM.sub("", html.unescape(title)).strip()
    title = PLACE_LAST.sub(r"\1, \3 \2", title)
    place = re.sub(r"\s*\(.*?\)$", "", source.name)
    return title if place.split(",")[0].lower() in title.lower() else f"{place}: {title}"


def links(source: Source, page: str) -> list[tuple[str, str]]:
    """The notice links of a page: (title, absolute url), first occurrence of each url."""
    page = COMMENT.sub("", page)  # notices taken off the page are often only commented out
    raw = ticker_items(page) if source.ticker else (row_items(page) if source.rows else []) + anchors(page)
    out, seen = [], set()
    for title, href in raw:
        url = urljoin(source.url, html.unescape(href.strip())) if href else source.url
        if source.ticker and url.startswith("http"):  # several ticker items can point at one page: one per text
            url = f"{url.split('#')[0]}#notice-{hashlib.sha1(title.encode()).hexdigest()[:8]}"
        if source.rows and url.split("#")[0] == source.url:  # a row without a page of its own: one per text
            url = f"{source.url}#notice-{hashlib.sha1(title.encode()).hexdigest()[:8]}"
        if not url.startswith("http") or url in seen or not source.keep(title, url):
            continue
        seen.add(url)
        out.append((title[:500], url[:1000]))
    return out


def secure() -> ssl.SSLContext:
    """Certificates are checked against the computer's own list, which knows the issuers Indian government sites use;
    some of those sites also still need the older TLS handshake (OP_LEGACY_SERVER_CONNECT)."""
    context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.options |= getattr(ssl, "OP_LEGACY_SERVER_CONNECT", 0x4)
    return context


def download(url: str) -> str:
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=20, follow_redirects=True, verify=secure()) as client:
        r = client.get(url)
        r.raise_for_status()
        return r.content[:MAX_BYTES].decode(r.encoding or "utf-8", errors="replace")


def file_days(urls: list[str]) -> dict[str, date]:
    """The day each file (PDF, picture) was uploaded, as the website tells it. A web page has no such day, and a
    website that does not answer is not asked again in this run."""
    days: dict[str, date] = {}
    if not urls:
        return days
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=8, follow_redirects=True, verify=secure()) as client:
        for url in urls:
            try:
                r = client.head(url)
                if r.is_success and "html" not in r.headers.get("content-type", "html"):
                    days[url] = parsedate_to_datetime(r.headers["last-modified"]).date()
            except httpx.HTTPError:
                break
            except (KeyError, ValueError, TypeError):  # the website does not tell it
                continue
    return days


def row_days(source: Source, page: str, today: date) -> dict[str, date]:
    """The newest date (not in the future) in the table or list row of each notice: many websites write the day in a
    column of its own, not in the title."""
    days: dict[str, date] = {}
    for _tag, row in ROW.findall(COMMENT.sub("", page)):
        text = clean(row)
        if len(text) > 1000:
            continue  # a layout table around the whole page
        items = links(source, row)
        past = [d for d in written_days(text) if 2010 <= d.year and d <= today]
        if past and len(items) == 1:
            days.setdefault(items[0][1].replace(" ", "%20"), max(past))
    return days


def too_old(row: ExamNotice, today: date) -> bool:
    """Published (or, without a date, found) more than a month ago, or its last day is over."""
    if row.show_until and row.show_until < today:
        return True
    if row.published_on is None and is_old(row.title, row.url, today):
        return True
    return (row.published_on or clock.aware(row.found_at).date()) < today - OLD_AFTER


def hide_old(db: Session, today: date) -> int:
    """Old notices leave the website and the waiting list. They are hidden, not deleted, so they are not found again."""
    old = [n for n in db.scalars(select(ExamNotice).where(ExamNotice.status.in_(("approved", "pending")))) if too_old(n, today)]
    for row in old:
        row.status = "hidden"
    db.commit()
    return len(old)


def read_source(db: Session, source: Source, fetch: Callable[[str], str] = download) -> dict:
    state = db.get(NoticeSource, source.code) or NoticeSource(code=source.code)
    db.add(state)
    now = clock.now()
    first_read = state.last_ok_at is None
    state.last_run_at = now
    try:
        page = fetch(source.url)
        found = links(source, page)
    except Exception as exc:  # network errors, HTTP errors: recorded for the admin page, the other sources go on
        state.last_error = f"{type(exc).__name__}: {exc}"[:500]
        state.last_new = 0
        db.commit()
        return {"source": source.code, "error": state.last_error}
    # Often no link is about our students (fresh_only sources): the page itself still works.
    on_page = len(anchors(page)) if source.fresh_only else len(found)
    in_row = {} if source.ticker else row_days(source, page, now.date())
    if in_row:
        for row in db.scalars(select(ExamNotice).where(ExamNotice.source == source.code, ExamNotice.published_on.is_(None))):
            row.published_on = in_row.get(row.url)

    def age(title: str, url: str) -> bool | None:
        old = is_old(title, url, now.date(), CLOSED_AFTER if source.show_days else OLD_AFTER)
        day = in_row.get(url.replace(" ", "%20"))
        return day < now.date() - OLD_AFTER if old is None and day else old

    ages = [(item, age(*item)) for item in found]
    found = [item for item, old in ages if not old]
    if source.fresh_only:
        undated = {item[1] for item, old in ages if old is None}
        extra = {url.replace(" ", "%20") for _, url in [i for i in found if i[1] in undated][FIRST_UNDATED:]} if first_read else set()
    else:
        extra = set()
    before = db.execute(select(ExamNotice.url, ExamNotice.title).where(ExamNotice.source == source.code)).all()
    known = {same_address(url) for url, _ in before}
    if source.rows:
        found = [(full_title(source, title)[:500], url.replace(" ", "%20")) for title, url in found]
    fresh = {}
    for title, url in found:
        if same_address(url) not in known:
            fresh.setdefault(same_address(url), (title, url))
    found = list(fresh.values())
    names = Counter([same_name(title) for _, title in before] + [same_name(title) for title, _ in found])
    uploaded = file_days([url for title, url in found if notice_date(url, title) is None and url not in in_row and url not in extra])
    new = 0
    for title, url in found:
        day = notice_date(url, title) or in_row.get(url) or uploaded.get(url)
        if names[same_name(title)] > 1:
            title = tell_apart(title, url, day)
        hide = url in extra or (day is not None and day < now.date() - OLD_AFTER)  # kept as hidden: not asked again
        db.add(ExamNotice(source=source.code, exam_code=source.exam_code, title=title, url=url,
                          status="hidden" if hide else "pending",
                          show_until=now.date() + timedelta(days=source.show_days) if source.show_days else None,
                          relevant=source.all_relevant or bool(AGRI.search(title)),
                          published_on=day, found_at=now))
        new += not hide
    state.last_ok_at, state.last_found, state.last_new, state.last_error = now, on_page, new, None
    db.commit()
    return {"source": source.code, "found": on_page, "new": new}


def read_all(db: Session, fetch: Callable[[str], str] = download) -> list[dict]:
    """The pages are downloaded side by side; the database is written one source at a time."""
    def page(source: Source) -> str | Exception:
        try:
            return fetch(source.url)
        except Exception as exc:
            return exc

    def ready(answer: str | Exception) -> Callable[[str], str]:
        def give(_url: str) -> str:
            if isinstance(answer, Exception):
                raise answer
            return answer
        return give

    with ThreadPoolExecutor(READERS) as pool:
        answers = list(pool.map(page, SOURCES))
    results = [read_source(db, s, ready(a)) for s, a in zip(SOURCES, answers)]
    hide_old(db, clock.now().date())
    return results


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
