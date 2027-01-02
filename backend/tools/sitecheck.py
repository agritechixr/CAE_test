"""Check the whole website: every page and link, the menus, login and logout, taking a test, and the admin pages.

    python -m tools.sitecheck                 run everything, print the report
    python -m tools.sitecheck --email         also email the report to the site inbox (the weekly job)
    python -m tools.sitecheck --live | --copy only one half

Two halves, run side by side:
  * The live site, only looked at: pages of the sitemap, the links on them, and the menus in a real browser.
    Nothing is typed, submitted or logged in to.
  * A private copy for everything that writes: a fresh SQLite database, its own accounts (@example.com) and its own
    ports, in a temporary folder that is deleted at the end. It runs outside backend/, so it does not read
    backend/.env: it has no mail, payment or Telegram settings and cannot reach the live database.
Weekly: LaunchAgent com.agriengg.sitecheck, Saturdays 06:30 (deploy/install-sitecheck.sh).
"""
import argparse
import html
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlparse

import httpx

BACKEND = Path(__file__).resolve().parents[1]
FRONTEND = BACKEND.parent / "frontend"
# NEXT_DIST_DIR=.next-check: the private copy runs that build (made from the working tree) instead of the live one.
BROWSER = Path(__file__).with_name("sitecheck_browser.mjs")
SITE = "https://agriengg-tests.in"
AGENT = "AgriEnggTests-SiteCheck-bot/1.0 (+https://agriengg-tests.in; once a week)"
API_PORT, WEB_PORT = 18100, 13100
SAMPLE = 40  # of the thousands of single-question pages, which all come from one template
OUTSIDE_MAX = 200
MENU_PAGES = ["/", "/login", "/signup", "/forgot-password", "/sample-result", "/refund-policy", "/help/hi", "/demo"]
HREF = re.compile(r'<a\b[^>]*?\bhref="([^"]+)"', re.I)
ASSET = re.compile(r'(?:src|href)="(/_next/static/[^"]+)"')
CANONICAL = re.compile(r'<link rel="canonical" href="([^"]+)"')
BROKEN = re.compile(r"Application error|Internal Server Error", re.I)
Result = dict  # {"area", "name", "ok", "detail"}; ok None: could not be checked


def result(area: str, name: str, ok: bool | None, detail: str = "") -> Result:
    return {"area": area, "name": name, "ok": ok, "detail": detail}


def page_links(url: str, text: str) -> set[str]:
    out = set()
    for href in HREF.findall(text):
        full = urldefrag(urljoin(url, html.unescape(href)))[0]
        if full.startswith(("http://", "https://")):
            out.add(full)
    return out


def get(client: httpx.Client, url: str) -> httpx.Response | str:
    """The answer, or what went wrong. One more try after a network error."""
    why = ""
    for attempt in range(2):
        try:
            return client.get(url)
        except httpx.HTTPError as exc:
            why = type(exc).__name__
            time.sleep(2 * (1 - attempt))
    return f"no answer ({why})"


def judge_outside(answer: httpx.Response | str) -> tuple[bool | None, str]:
    """Another website's link: many refuse automatic readers, which does not mean that the link is broken."""
    if isinstance(answer, str):
        return None, answer
    if answer.status_code in (404, 410):
        return False, f"error {answer.status_code}"
    return (True, "") if answer.status_code < 400 else (None, f"answered {answer.status_code}")


def check_links(extra: set[str]) -> list[Result]:
    """Every page of the sitemap (a sample of the question pages), every link found on them, and their files."""
    out: list[Result] = []
    with httpx.Client(headers={"User-Agent": AGENT}, timeout=30, follow_redirects=True) as client:
        sitemap = get(client, f"{SITE}/sitemap.xml")
        if isinstance(sitemap, str) or sitemap.status_code != 200:
            return [result("Live links", "/sitemap.xml", False, str(sitemap))]
        urls = re.findall(r"<loc>([^<]+)</loc>", sitemap.text)
        single = [u for u in urls if "/pyq/q/" in u]
        todo = {html.unescape(u).rstrip("/") or SITE for u in urls if "/pyq/q/" not in u}
        todo |= set(random.sample(single, min(SAMPLE, len(single)))) | {SITE + p for p in MENU_PAGES} | extra
        listed = {html.unescape(u).rstrip("/") for u in urls}
        for u in sorted({u for u in urls if urls.count(u) > 1} if len(set(urls)) < len(urls) else ()):
            out.append(result("Live links", u.removeprefix(SITE), False, "two pages have the same address, so only one opens"))
        found_on: dict[str, str] = {}
        done, outside, assets = set(), set(), set()

        def read(url: str) -> tuple[str, httpx.Response | str]:
            return url, get(client, url)

        with ThreadPoolExecutor(4) as pool:
            for _ in range(3):  # the sitemap, then the links on those pages, then the links on those
                batch, todo = sorted(todo - done), set()
                for url, answer in pool.map(read, batch):
                    done.add(url)
                    path = url.removeprefix(SITE) or "/"
                    if isinstance(answer, str) or answer.status_code != 200:
                        why = answer if isinstance(answer, str) else f"error {answer.status_code}"
                        out.append(result("Live links", path, False, why + (f", link on {found_on[url]}" if url in found_on else "")))
                        continue
                    out.append(result("Live links", path, not BROKEN.search(answer.text), "shows an error message"
                                      if BROKEN.search(answer.text) else ""))
                    if "text/html" not in answer.headers.get("content-type", ""):
                        continue
                    if url in listed:  # Google shows a page only if it names itself as the main address
                        main = CANONICAL.search(answer.text)
                        main = html.unescape(main.group(1)).rstrip("/") if main else "none"
                        if main != url or str(answer.url).rstrip("/") != url:
                            out.append(result("Live links", f"{path} tells Google its own address", False,
                                              f"it says {main}" if main != url else f"it sends people to {answer.url}"))
                    assets.update(ASSET.findall(answer.text))
                    for link in page_links(url, answer.text):
                        host, where = urlparse(link).netloc, urlparse(link).path
                        if host not in (urlparse(SITE).netloc, "www." + urlparse(SITE).netloc):
                            outside.add(link)
                            found_on.setdefault(link, path)
                        elif "/pyq/q/" not in link and not where.startswith(("/student", "/admin", "/api/", "/cdn-cgi/")):
                            link = link.rstrip("/")
                            found_on.setdefault(link, path)
                            todo.add(link)
            for url, answer in pool.map(read, [SITE + a for a in sorted(assets)]):
                ok = not isinstance(answer, str) and answer.status_code == 200
                out.append(result("Live files (styles, scripts)", url.removeprefix(SITE), ok,
                                  "" if ok else answer if isinstance(answer, str) else f"error {answer.status_code}"))
        for path in ("/api/v1/admin/tests", "/api/v1/admin/questions"):
            answer = get(client, SITE + path)
            code = answer if isinstance(answer, str) else answer.status_code
            out.append(result("Live links", f"{path} is closed to visitors", code == 401, str(code)))
        by_host: dict[str, list[str]] = {}
        for url in sorted(outside)[:OUTSIDE_MAX]:
            by_host.setdefault(urlparse(url).netloc, []).append(url)

        def read_host(links: list[str]) -> list[Result]:  # one request at a time per website, never a rush
            rows = []
            for url in links:
                ok, why = judge_outside(get(client, url))
                rows.append(result("Links to other websites", url, ok, f"{why}, link on {found_on[url]}" if why else ""))
                time.sleep(0.5)
            return rows

        with ThreadPoolExecutor(8) as pool:
            for rows in pool.map(read_host, by_host.values()):
                out += rows
    return out


def node() -> str:
    for p in ("/opt/homebrew/opt/node@22/bin/node", shutil.which("node")):
        if p and Path(p).exists():
            return p
    raise RuntimeError("node was not found")


def browser(mode: str, base: str, work: Path, **env: str) -> tuple[list[Result], set[str]]:
    rows, links = [], set()
    try:
        run = subprocess.run([node(), str(BROWSER), mode, base, str(work)], capture_output=True, text=True, timeout=600,
                             env={**os.environ, **env})
        output, why = run.stdout, run.stderr.strip()[-300:] if run.returncode else ""
    except subprocess.TimeoutExpired as exc:
        output, why = (exc.stdout or b"").decode(), "took more than 10 minutes"
    for line in output.splitlines():
        row = json.loads(line)
        if "links" in row:
            links = set(row["links"])
        else:
            rows.append(row)
    if why:
        rows.append(result("Browser", f"the {mode} check finished", False, why))
    return rows, links


def check_live(work: Path) -> list[Result]:
    rows, links = browser("live", SITE, work)
    own = {urldefrag(u)[0].rstrip("/") for u in links if u.startswith(SITE + "/")}
    own = {u for u in own if not re.search(r"\.in/(student|admin|api|cdn-cgi|pyq/q)(/|$)", u)}
    return rows + check_links(own)


def logged_code(work: Path) -> str:
    for _ in range(40):
        codes = re.findall(r"\b(\d{6})\b", "\n".join(x for x in (work / "api.log").read_text().splitlines() if "OTP" in x))
        if codes:
            return codes[-1]
        time.sleep(0.1)
    raise RuntimeError("the copy did not log a login code")


def seed_copy(base: str, env: dict[str, str], work: Path) -> str:
    """An admin account and one small published test, made through the copy's own API. Returns the test's address."""
    with httpx.Client(base_url=base, timeout=30) as c:
        def call(method: str, path: str, **body) -> dict:
            r = c.request(method, "/api/v1" + path, json=body or None)
            if r.status_code >= 400:
                raise RuntimeError(f"{path}: {r.status_code} {r.text[:200]}")
            return r.json() if r.content else {}

        who = "admin.check@example.com"
        call("POST", "/auth/signup", name="Admin Check", email=who, phone="9876500009", password="secret123")
        call("POST", "/auth/otp/request", identifier=who)
        code = logged_code(work)  # the owner's code is never shown on screen: the copy writes it to its own log
        subprocess.run([sys.executable, "-m", "app.auth.manage", "make-admin", who], cwd=work, env=env, check=True,
                       capture_output=True)
        call("POST", "/auth/otp/verify", identifier=who, otp=code)
        subject = next(s for s in call("GET", "/admin/catalog/subjects") if s["code"] == "FARM_MACHINERY")
        topic = subject["topics"][0]
        ids = []
        for n in (1, 2, 3):
            made = call("POST", "/admin/questions", type="MCQ", stem=f"Check question {n}: what is {n} + {n}?", difficulty="easy",
                        options=[{"content": str(2 * n), "is_correct": True}, {"content": "50"}, {"content": "60"}],
                        subject_id=subject["id"], topic_id=topic["id"], exam_codes=["GATE_AG"], solution=f"{n} + {n} = {2 * n}.")
            for action in ("submit", "publish"):
                call("POST", f"/admin/questions/{made['public_id']}/status", action=action)
            ids.append(made["public_id"])
        test = call("POST", "/admin/tests", title="Site check test", exam_code="GATE_AG", kind="full_length",
                    duration_minutes=30, is_free=True)
        call("PUT", f"/admin/tests/{test['id']}/sections", sections=[{"name": "Technical", "marking_scheme_code": "GATE",
             "questions": [{"question_id": q, "marks": "1"} for q in ids]}])
        slug = call("POST", f"/admin/tests/{test['id']}/status", action="publish")["slug"]
        call("POST", "/admin/series", title="Site check pack", exam_code="GATE_AG", price_rupees=499, validity_days=365,
             items=[{"test_id": test["id"]}])
        return slug


def wait_for(url: str, seconds: int = 60) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if httpx.get(url, timeout=5).status_code < 500:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    raise RuntimeError(f"{url} did not start")


def port_in_use(port: int) -> bool:
    import socket
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) == 0


def check_copy(work: Path) -> list[Result]:
    if port_in_use(API_PORT) or port_in_use(WEB_PORT):
        return [result("Private copy", "starts", False, f"port {API_PORT} or {WEB_PORT} is already in use")]
    env = {k: os.environ[k] for k in ("HOME", "PATH", "LANG", "TMPDIR") if k in os.environ}  # none of the live settings
    env |= {"PYTHONPATH": str(BACKEND), "DATABASE_URL": f"sqlite:///{work}/check.db", "ENVIRONMENT": "development",
            "RATE_LIMITS": "false", "OTP_DELIVERY": "console", "OTP_RESEND_SECONDS": "0", "OTP_MAX_SENDS_PER_WINDOW": "50",
            "PYTHONUNBUFFERED": "1", "OWNER_EMAILS": "admin.check@example.com", "SITE_URL": f"http://localhost:{WEB_PORT}"}
    api, web = f"http://127.0.0.1:{API_PORT}", f"http://localhost:{WEB_PORT}"
    running: list[subprocess.Popen] = []
    try:
        subprocess.run([sys.executable, "-m", "tools.ci_seed_db"], cwd=work, env=env, check=True, capture_output=True)
        with (work / "api.log").open("w") as api_log, (work / "web.log").open("w") as web_log:
            running.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(API_PORT)],
                                            cwd=work, env=env, stdout=api_log, stderr=api_log))
            running.append(subprocess.Popen([node(), "node_modules/next/dist/bin/next", "start", "-p", str(WEB_PORT)],
                                            cwd=FRONTEND, stdout=web_log, stderr=web_log,
                                            env={k: v for k, v in env.items() if k in ("HOME", "PATH", "TMPDIR", "LANG")}
                                            | {"API_INTERNAL_URL": api, "NODE_ENV": "production"}
                                            | {k: os.environ[k] for k in ("NEXT_DIST_DIR",) if k in os.environ}))
        wait_for(f"{api}/api/health")
        wait_for(f"{web}/login")
        slug = seed_copy(api, env, work)
        # Before anything is typed: the copy's website must be talking to the copy's backend.
        titles = [t["title"] for t in httpx.get(f"{web}/api/v1/catalog/tests", timeout=30).json()]
        if titles != ["Site check test"]:
            return [result("Private copy", "uses its own database", False, f"stopped: it shows {len(titles)} tests")]
        return browser("copy", web, work, CHECK_SLUG=slug)[0]
    except (RuntimeError, OSError, httpx.HTTPError, subprocess.CalledProcessError) as exc:
        return [result("Private copy", "starts", False, f"{type(exc).__name__}: {exc}")]
    finally:
        for p in running:  # only the two programs started above
            p.terminate()
        for p in running:
            try:
                p.wait(15)
            except subprocess.TimeoutExpired:
                p.kill()


def summary(rows: list[Result], minutes: float) -> tuple[str, str]:
    """(subject, report) in plain words."""
    bad = [r for r in rows if r["ok"] is False]
    unsure = [r for r in rows if r["ok"] is None]
    subject = f"Weekly website check: {len(bad)} problem(s) found" if bad else "Weekly website check: everything works"
    lines = [f"{sum(r['ok'] is True for r in rows)} checks passed, {len(bad)} failed ({minutes:.0f} min).", ""]
    if bad:
        lines += ["Problems:"] + [f"- {r['area']}: {r['name']}: {r['detail'] or 'failed'}" for r in bad[:60]]
        if len(bad) > 60:
            lines.append(f"- and {len(bad) - 60} more, in the log")
        lines.append("")
    passed, total = Counter(r["area"] for r in rows if r["ok"]), Counter(r["area"] for r in rows if r["ok"] is not None)
    lines += ["What was checked:"] + [f"- {area}: {passed[area]} of {n} passed" for area, n in total.items()]
    if unsure:
        hosts = ", ".join(sorted({urlparse(r["name"]).netloc for r in unsure}))
        lines += ["", f"{len(unsure)} links to other websites could not be checked, because those websites did not answer "
                      f"or refuse automatic checks: {hosts}"]
    return subject, "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--email", action="store_true", help="email the report to the site inbox")
    ap.add_argument("--live", action="store_true", help="only the live site")
    ap.add_argument("--copy", action="store_true", help="only the private copy")
    ap.add_argument("--json", type=Path, help="also save every single result here")
    args = ap.parse_args()
    both = args.live == args.copy
    began = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="sitecheck-", ignore_cleanup_errors=True) as tmp, ThreadPoolExecutor(2) as pool:
        jobs = [pool.submit(f, Path(tmp)) for f, on in ((check_live, both or args.live), (check_copy, both or args.copy)) if on]
        rows = [r for j in jobs for r in j.result()]
    subject, report = summary(rows, (time.monotonic() - began) / 60)
    print(f"{datetime.now():%Y-%m-%d %H:%M} {subject}\n{report}\n", flush=True)
    if args.json:
        args.json.write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    if args.email:
        from app.core.config import get_settings
        from app.watchdog import email
        print("report emailed" if email(get_settings(), subject, report) else "the report could not be emailed", flush=True)
    return 1 if any(r["ok"] is False for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
