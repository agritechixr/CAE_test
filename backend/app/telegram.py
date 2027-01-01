"""Telegram posts: the site's own bot shares the daily quiz, a free-test poster twice a day (TELEGRAM_PROMO=true,
see app/promo.py), approved notices of our exams, newly opened full mocks and, on Sunday, one post with the
other links approved in the week (jobs, state exams). An admin can also share one notice at once from
Admin > Notifications (share_notice); that one is not posted again.

The bot posts only where it has been added: the site's own channel (bot made an administrator) and groups whose
admins added it. Nothing is ever sent to people one by one. Set in backend/.env (never in the repo):

    TELEGRAM_BOT_TOKEN=<the token @BotFather gives>
    TELEGRAM_CHATS=@yourchannel,-1001234567890     (channel usernames or chat ids, comma-separated)

Run once a day (a LaunchAgent at 8:00 on the Mac, or cron on a server):
    python -m app.telegram            post what is new (each thing once: state in data/telegram_state.json)
    python -m app.telegram chats      list the groups and channels the bot has been added to, with their ids
    python -m app.telegram test       send a short test message to every chat
    python -m app.telegram promo      the free-test poster (a LaunchAgent at 10:00 and 20:00; TELEGRAM_PROMO=true)
"""
import fcntl
import json
import re
import shutil
import unicodedata
import sys
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path

import httpx
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app import practice, promo
from app.mocktests import daily, engine
from app.core import clock
from app.core.config import Settings, get_settings
from app.core.db import SessionLocal
from app.models import Examination, MockTest, Question
from app.models.enums import MockTestKind, PublishStatus
from app.models.notices import ExamNotice
from app.notices.sources import JOB_CODES

API = "https://api.telegram.org/bot{token}/{method}"
STATE_FILE = Path("data/telegram_state.json")
# Notices already sent, {id: time}. Not in STATE_FILE: the website writes here too, while a daily run may be going on.
SHARED_FILE = Path("data/telegram_shared.json")
# A copy of each shared poster, in a folder per day, to upload to Instagram: exam/instagram/DATE (not in git)
SHARED_DIR = Path(__file__).resolve().parents[2] / "instagram"
KEEP_SHARED = timedelta(days=5)  # then the day's folder is deleted
# Telegram's limits for a quiz poll
POLL_QUESTION, POLL_OPTION, POLL_EXPLANATION = 300, 100, 200


class Telegram:
    def __init__(self, token: str, client: httpx.Client | None = None):
        self.token = token
        self.http = client or httpx.Client(timeout=20)

    def call(self, method: str, **params) -> dict | list:
        r = self.http.post(API.format(token=self.token, method=method), json=params)
        data = r.json()
        if not data.get("ok"):
            raise RuntimeError(f"Telegram {method}: {data.get('description', r.status_code)}")
        return data["result"]

    def message(self, chat: str, html: str) -> None:
        self.call("sendMessage", chat_id=chat, text=html, parse_mode="HTML", link_preview_options={"is_disabled": True})

    def photo(self, chat: str, png: bytes, caption_html: str) -> None:
        r = self.http.post(API.format(token=self.token, method="sendPhoto"),
                           data={"chat_id": chat, "caption": caption_html, "parse_mode": "HTML"},
                           files={"photo": ("free-test.png", png, "image/png")})
        data = r.json()
        if not data.get("ok"):
            raise RuntimeError(f"Telegram sendPhoto: {data.get('description', r.status_code)}")

    def quiz(self, chat: str, question: str, options: list[str], correct: int, explanation: str) -> None:
        self.call("sendPoll", chat_id=chat, question=question, options=[{"text": o} for o in options],
                  type="quiz", correct_option_id=correct, is_anonymous=True, explanation=explanation)


# ---------------- what to post ----------------

def plain(text: str) -> str | None:
    """Question text as plain Telegram text, or None when it needs formulas, tables or pictures to read."""
    if re.search(r"\$|\\\(|\\\[|!\[|<img|\|\s*-{3}", text):
        return None
    text = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: m.group(1) or m.group(2), text)
    text = re.sub(r"[`*_]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def short(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"


def quiz_poll(db: Session, q: Question) -> tuple[str, list[str], int, str] | None:
    """(question, options, correct index, explanation) when the question fits a Telegram quiz poll."""
    stem = plain(q.stem)
    options = [plain(o.content) for o in sorted(q.options, key=lambda o: o.position)]
    correct = [i for i, o in enumerate(sorted(q.options, key=lambda o: o.position)) if o.is_correct]
    if not stem or any(o is None or len(o) > POLL_OPTION for o in options) or len(correct) != 1 or len(options) < 2:
        return None
    label = practice.exam_label(db, q)
    question = f"[{label}] {stem}"
    if len(question) > POLL_QUESTION:
        return None
    explanation = short(plain(q.solution or "") or "See the worked solution on the website.", POLL_EXPLANATION)
    return question, options, correct[0], explanation


def daily_quiz_post(db: Session, day) -> tuple[tuple[str, list[str], int, str] | None, int]:
    """The first of the day's quiz questions that fits a poll, and how many questions the day's quiz has."""
    qs = practice.questions_for(db, day)
    for q in qs:
        poll = quiz_poll(db, q)
        if poll:
            return poll, len(qs)
    return None, len(qs)


def link(settings: Settings, path: str, campaign: str) -> str:
    sep = "&" if "?" in path else "?"
    return f"{settings.site_url.rstrip('/')}{path}{sep}utm_source=telegram&utm_campaign={campaign}"


def footer(settings: Settings, signup: bool = True) -> str:
    """The same ending on every post: where to follow us, sign up and practise. signup=False: the post has that link already."""
    site = escape(settings.site_url.rstrip("/"))
    lines = ["", "", "🔔 <b>Follow us for daily exam updates</b>"]
    channel = next((c for c in chats(settings) if c.startswith("@")), None)
    if channel:
        lines.append(f"Telegram: https://t.me/{escape(channel[1:])}")
    if settings.whatsapp_channel:
        lines.append(f"WhatsApp: {escape(settings.whatsapp_channel)}")
    if settings.instagram_page:
        lines.append(f"Instagram: {escape(settings.instagram_page)}")
    if settings.linkedin_page:
        lines.append(f"LinkedIn: {escape(settings.linkedin_page)}")
    if signup:
        lines.append(f"👉 <b>Sign up free</b>: {site}/signup")
    lines.append(f"📝 <b>Practise mock tests</b>: {site}/mock-tests?utm_source=telegram")
    return "\n".join(lines)


def notice_path(n: ExamNotice) -> str:
    """The notice's page on the site (same rule as the website's noticePath)."""
    words = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", n.title.lower())).strip("-")[:70].rstrip("-")
    return f"/notices/{n.id}" + (f"-{words}" if words else "")


@contextmanager
def shared_notices():
    """{notice id: when it was sent}, locked while in use (website and daily job) and saved at the end if it changed."""
    SHARED_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(SHARED_FILE.with_suffix(".lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        shared = read_shared()
        before = dict(shared)
        try:
            yield shared
        finally:
            if shared != before:
                tmp = SHARED_FILE.with_suffix(".tmp")
                tmp.write_text(json.dumps(shared, indent=1))
                tmp.replace(SHARED_FILE)


def read_shared() -> dict[str, str]:
    try:
        return json.loads(SHARED_FILE.read_text())
    except (FileNotFoundError, ValueError):
        return {}


def notice_post(n: ExamNotice, settings: Settings) -> str:
    exam = f"[{escape(n.exam_code.replace('_', ' '))}] " if n.exam_code else ""
    heading = "🔬 <b>Project job</b>" if n.source in JOB_CODES else "📢 <b>Exam notice</b>"
    return (f"{heading} {exam}{escape(n.title)}\nOfficial: {escape(n.url)}\n"
            f"Details: {escape(link(settings, notice_path(n), 'notice'))}{footer(settings)}")


class AlreadyShared(Exception):
    pass


def share_notice(n: ExamNotice, settings: Settings, bot: Telegram) -> tuple[int, int]:
    """Send one notice now to the channel and every group: (chats that got it, all chats). Sent only once."""
    with shared_notices() as shared:
        if str(n.id) in shared:
            raise AlreadyShared
        to = targets(settings, load_state())
        text = notice_post(n, settings)
        sent = len(to) - len(each(to, lambda chat: bot.message(chat, text)))
        if sent:
            shared[str(n.id)] = clock.now().isoformat()
        return sent, len(to)


def new_notices(db: Session, since: datetime) -> list[ExamNotice]:
    """Notices of an exam on the site, approved since the last run: posted the next morning, one message each."""
    return list(db.scalars(select(ExamNotice).where(ExamNotice.status == "approved", ExamNotice.decided_at > since,
                                                    ExamNotice.exam_code.is_not(None), ExamNotice.exam_code != "")
                           .order_by(ExamNotice.decided_at)))


WEEKLY_LINKS = 20  # in one post; the rest are on the website's notices page


def week_links(db: Session, since: datetime, today: date) -> list[ExamNotice]:
    """The other approved links (jobs, state exams) since the last weekly post, without those already over."""
    return list(db.scalars(select(ExamNotice).where(
        ExamNotice.status == "approved", ExamNotice.decided_at > since,
        or_(ExamNotice.exam_code.is_(None), ExamNotice.exam_code == ""),
        or_(ExamNotice.show_until.is_(None), ExamNotice.show_until >= today))
        .order_by(ExamNotice.relevant.desc(), ExamNotice.decided_at.desc(), ExamNotice.id)))


def week_links_post(rows: list[ExamNotice], settings: Settings) -> str:
    lines = ["🌾 <b>Agriculture jobs and exam notices this week</b>"]
    shown = rows[:WEEKLY_LINKS]
    for heading, part in (("📝 Exams and government posts", [n for n in shown if n.source not in JOB_CODES]),
                          ("🔬 Project jobs and interviews", [n for n in shown if n.source in JOB_CODES])):
        if part:
            lines += ["", f"<b>{heading}</b>"]
            lines += [f'{i}. <a href="{escape(n.url)}">{escape(short(n.title, 130))}</a>' for i, n in enumerate(part, 1)]
    more = len(rows) - len(shown)
    lines += ["", (f"{more} more, and all" if more else "All") + f" notices: {escape(link(settings, '/notices', 'weekly-links'))}",
              "Tap a line to open the official page. Check the last date there before you apply."]
    return "\n".join(lines) + footer(settings)


def post_week_links(db: Session, settings: Settings, bot: Telegram, state: dict, now: datetime, day: date) -> list[str]:
    """Once a week, on Sunday (or the next run, when the Mac was off). Nothing is sent in a week without links."""
    sunday = day - timedelta(days=(day.weekday() + 1) % 7)
    if state.get("links_week") == sunday.isoformat():
        return []
    first = "links_week" not in state
    if first and day != sunday:  # started in the middle of a week: wait for Sunday
        state["links_week"] = sunday.isoformat()
        return []
    since = datetime.fromisoformat(state["links_since"]) if state.get("links_since") else now - timedelta(days=7)
    with shared_notices() as shared:
        rows = [n for n in week_links(db, since, day) if str(n.id) not in shared]
        state["links_week"], state["links_since"] = sunday.isoformat(), now.isoformat()
        if not rows:
            return []
        text, to = week_links_post(rows, settings), targets(settings, state)
        failed = each(to, lambda chat: bot.message(chat, text))
        if len(failed) < len(to):
            shared.update({str(n.id): now.isoformat() for n in rows[:WEEKLY_LINKS]})
    return failed + [f"weekly links ({len(rows)})"]


def opened_mocks(db: Session, since: datetime, now: datetime) -> list[tuple[MockTest, str]]:
    """Full-length mocks that opened since the last run (released on their date, or published with no date)."""
    rows = db.execute(select(MockTest, Examination.short_name).join(Examination, Examination.id == MockTest.examination_id)
                      .where(MockTest.status == PublishStatus.PUBLISHED, MockTest.kind == MockTestKind.FULL_LENGTH,
                             MockTest.demo_of_id.is_(None), Examination.is_active)).all()
    out = []
    for t, exam in rows:
        opened = clock.aware(t.release_at) if t.release_at else None
        if opened and since < opened <= now:
            out.append((t, exam))
    return out


def new_mocks_post(opened: list[tuple[MockTest, str]], settings: Settings) -> str:
    """This release: how many new full mocks each exam got, with a link to each exam's tests."""
    from app.release import next_release
    by_exam: dict[str, int] = {}
    for _, exam in opened:
        by_exam[exam] = by_exam.get(exam, 0) + 1
    lines = [f"🆕 <b>New this month: {len(opened)} full mock tests</b>", ""]
    lines += [f"✅ <b>{escape(e)}</b>: +{n}" for e, n in by_exam.items()]
    lines += ["", f"👉 {escape(link(settings, '/mock-tests', 'release'))}",
              f"New tests open on the 1st of every month. Next: {next_release():%-d %B}."]
    return "\n".join(lines) + footer(settings)


# ---------------- state and run ----------------

def load_state() -> dict:
    try:
        return json.loads(STATE_FILE.read_text())
    except (FileNotFoundError, ValueError):
        return {}


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1))
    tmp.replace(STATE_FILE)


def chats(settings: Settings) -> list[str]:
    """The chats set in backend/.env (the site's own channel)."""
    return [c.strip() for c in settings.telegram_chats.split(",") if c.strip()]


def targets(settings: Settings, state: dict) -> list[str]:
    """The site's channel, the groups named in TELEGRAM_GROUPS, and every group whose admins have added the bot
    (found by discover_groups). Only the site's channel gets the pinned list."""
    out = chats(settings)
    for g in [g.strip() for g in settings.telegram_groups.split(",") if g.strip()] + list(state.get("groups", {})):
        if g not in out:
            out.append(g)
    return out


def each(chats_: list[str], send) -> list[str]:
    """Send to every chat; a chat that refuses (the bot not added yet, or removed) is noted and the rest still get it."""
    failed = []
    for chat in chats_:
        try:
            send(chat)
        except (RuntimeError, httpx.HTTPError) as e:
            failed.append(f"not sent to {chat}: {e}")
    return failed


def discover_groups(bot: Telegram, state: dict) -> list[str]:
    """Note the groups the bot was added to or removed from since the last run (Telegram keeps these for 24 hours,
    and the runs are at most 13 hours apart). Returns what changed."""
    changes = []
    updates = bot.call("getUpdates", offset=state.get("update_offset", 0), allowed_updates=["my_chat_member"])
    groups = state.setdefault("groups", {})
    for u in updates:
        state["update_offset"] = u["update_id"] + 1
        m = u.get("my_chat_member") or {}
        chat = m.get("chat") or {}
        if chat.get("type") not in ("group", "supergroup"):
            continue
        cid, status = str(chat["id"]), (m.get("new_chat_member") or {}).get("status")
        if status in ("member", "administrator") and cid not in groups:
            groups[cid] = chat.get("title") or ""
            changes.append(f"joined group {groups[cid]}")
        elif status in ("left", "kicked") and cid in groups:
            changes.append(f"left group {groups.pop(cid)}")
    return changes


def free_list(db: Session, settings: Settings) -> str:
    """The pinned message: every way to practise free, and each exam's free tests."""
    rows = db.execute(select(MockTest.title, Examination.code, Examination.short_name)
                      .join(Examination, Examination.id == MockTest.examination_id)
                      .where(MockTest.status == PublishStatus.PUBLISHED, MockTest.is_free, MockTest.demo_of_id.is_(None),
                             Examination.is_active)
                      .order_by(Examination.display_order, Examination.short_name, MockTest.kind, MockTest.title)).all()
    L = lambda path: escape(link(settings, path, "pinned"))  # noqa: E731
    lines = ["📌 <b>Everything free on AgriEngg</b>", "",
             f"🆓 <b>Free GATE AG mock every day</b>, 10 AM to midnight (a new one daily): {L('/demo')}",
             f"✍️ <b>Try 10 questions, no sign-up</b>: {L('/try')}",
             f"🧠 <b>Daily quiz</b>, 5 previous-year questions: {L('/daily-quiz')}",
             f"📄 <b>Previous-year questions with answers</b>: {L('/pyq')}", ""]
    exams: dict[str, tuple[str, list[str]]] = {}
    for title, code, short_name in rows:
        exams.setdefault(code, (short_name, []))[1].append(title)
    for code, (short_name, titles) in exams.items():
        lines.append(f"<b>{escape(short_name)}</b>: {L(f'/mock-tests/{code}')}")
        lines += [f"• {escape(t)}" for t in titles]
        lines.append("")
    lines.append("Free tests need a free account. Share with friends preparing for these exams.")
    text = "\n".join(lines)
    end = footer(settings)
    room = 4000 - len(end)
    return (text if len(text) <= room else text[:room - 10].rsplit("\n", 1)[0] + "\n…") + end


def pin_free_list(db: Session, settings: Settings, bot: Telegram, state: dict) -> list[str]:
    """Keep one pinned "everything free" message in the site's channel: posted and pinned once, then edited in place
    when the list changes (no new message each time)."""
    text = free_list(db, settings)
    pinned = state.setdefault("pinned", {})
    done = []
    for chat in chats(settings):
        mine = pinned.get(chat)
        if mine and mine.get("text") == text:
            continue
        try:
            if mine:
                bot.call("editMessageText", chat_id=chat, message_id=mine["id"], text=text, parse_mode="HTML",
                         link_preview_options={"is_disabled": True})
                done.append(f"pinned list updated in {chat}")
            else:
                sent = bot.call("sendMessage", chat_id=chat, text=text, parse_mode="HTML",
                                link_preview_options={"is_disabled": True}, disable_notification=True)
                bot.call("pinChatMessage", chat_id=chat, message_id=sent.get("message_id"), disable_notification=True)
                done.append(f"pinned list posted in {chat}")
            pinned[chat] = {"id": mine["id"] if mine else sent.get("message_id"), "text": text}
        except RuntimeError as e:  # e.g. the bot may not pin there, or the message was deleted
            if mine and "not found" in str(e).lower():
                pinned.pop(chat, None)  # posted again next run
            done.append(f"pinned list failed in {chat}: {e}")
    return done


def first_name(full: str) -> str:
    """"Ravi Kumar" -> "Ravi K." (never a full name in public)."""
    parts = full.split()
    return f"{parts[0]} {parts[-1][0]}." if len(parts) > 1 else (parts[0] if parts else "A student")


def weekly_toppers(db: Session, users, now: datetime, top: int = 5) -> list[tuple[str, str, str, float]]:
    """The week's best first attempts (one per student, admins left out): (name, exam, test, percent)."""
    from app.models import Attempt
    from app.models.enums import AttemptStatus
    rows = db.execute(select(Attempt, MockTest.title, Examination.short_name)
                      .join(MockTest, MockTest.id == Attempt.mock_test_id)
                      .join(Examination, Examination.id == MockTest.examination_id)
                      .where(Attempt.status != AttemptStatus.IN_PROGRESS, Attempt.attempt_number == 1,
                             Attempt.submitted_at >= now - timedelta(days=7), Attempt.max_score > 0,
                             Attempt.score.is_not(None))).all()
    best: dict[str, tuple[str, str, str, float]] = {}
    for a, title, exam in rows:
        u = users.get(str(a.user_id))
        if u is None or u.role == "admin":
            continue
        pct = round(float(a.score) / float(a.max_score) * 100, 1)
        if pct > 0 and (str(a.user_id) not in best or pct > best[str(a.user_id)][3]):
            best[str(a.user_id)] = (first_name(u.name), exam, title, pct)
    return sorted(best.values(), key=lambda x: -x[3])[:top]


def toppers_post(rows, settings: Settings) -> str:
    medals = ["🥇", "🥈", "🥉", "4.", "5."]
    lines = ["🏆 <b>This week's top scorers on AgriEngg</b>", ""]
    lines += [f"{medals[i]} <b>{escape(n)}</b>: {p:g}% in {escape(t)} ({escape(e)})" for i, (n, e, t, p) in enumerate(rows)]
    lines += ["", f"Your name could be here next Sunday. Take a free test: {escape(link(settings, '/demo', 'toppers'))}"]
    return "\n".join(lines) + footer(settings)


def run(db: Session, settings: Settings, bot: Telegram, state: dict) -> list[str]:
    """Post what is new to every chat; returns what was posted. `state` is updated in place."""
    now = clock.now()
    since = datetime.fromisoformat(state["last_run"]) if state.get("last_run") else now - timedelta(days=1)
    posted: list[str] = []
    targets_ = targets(settings, state)
    if settings.telegram_promo:
        posted += pin_free_list(db, settings, bot, state)

    day = practice.today()
    if state.get("quiz_day") != day.isoformat():
        poll, size = daily_quiz_post(db, day)
        def quiz_post(chat):
            if poll:
                bot.quiz(chat, *poll)
            bot.message(chat, f"🧠 <b>Today's quiz</b>: {size} previous-year questions with worked solutions, free.\n"
                              f"{escape(link(settings, '/daily-quiz', 'quiz'))}{footer(settings)}")
        posted += each(targets_, quiz_post)
        state["quiz_day"] = day.isoformat()
        posted.append(f"daily quiz {day} ({'poll + link' if poll else 'link only'})")

    with shared_notices() as shared:
        for n in new_notices(db, since):
            if str(n.id) in shared:  # an admin has already shared it
                continue
            text = notice_post(n, settings)
            failed = each(targets_, lambda chat: bot.message(chat, text))
            if len(failed) < len(targets_):
                shared[str(n.id)] = now.isoformat()
            posted += failed + [f"notice {n.id}"]

    opened = opened_mocks(db, since, now)
    if len(opened) > 2:  # a monthly release (app/release.py): one message with every exam, not one per mock
        text = new_mocks_post(opened, settings)
        posted += each(targets_, lambda chat: bot.message(chat, text))
        posted.append(f"new mocks ({len(opened)})")
    else:
        for t, exam in opened:
            text = (f"🆕 <b>New full mock open</b>: {escape(t.title)} ({escape(exam)})\n"
                    f"{escape(link(settings, f'/student/tests/{t.slug}', 'mock'))}{footer(settings)}")
            posted += each(targets_, lambda chat: bot.message(chat, text))
            posted.append(f"mock {t.slug}")

    posted += post_week_links(db, settings, bot, state, now, day)
    state["last_run"] = now.isoformat()
    return posted


def post_promo(db: Session, settings: Settings, bot: Telegram, state: dict, slot: int | None = None,
               users=None, keep: Path | None = None) -> list[str]:
    """The combined exams poster (app/promo.py): twice a day (slot 0 = the 10:00 run, 1 = the 21:00 run).
    Each slot posts once; a run the Mac missed while asleep posts for the slot of the hour it runs at.
    `keep`: also save the poster there, as DATE/telegram-poster-morning.png or -night.png, with
    an Instagram caption in DATE/captions.txt."""
    now = clock.now().astimezone(practice.IST)
    slot = (0 if now.hour < 15 else 1) if slot is None else slot
    key = f"{now.date().isoformat()}/{slot}"
    if not settings.telegram_promo or key in state.get("promo_slots", []):
        return []
    posted = []
    site = settings.site_url.split("//")[-1].rstrip("/")
    from app.commerce import early as early_offer  # free for the first students, while places are left
    total = settings.early_free_students
    left = early_offer.places_left(db, total) if total > 0 else 0
    offer = promo.Early(left, total) if left else None
    daily_test = daily.for_day(db, now.date()) if slot == 0 else None  # 10:00: today's free GATE AG mock opens
    png = promo.all_exams_poster(site, now.date(), offer, slot)
    text = promo.all_exams_caption(lambda path, campaign: link(settings, path, campaign), now.date(), offer,
                                   daily_test.slug if daily_test else None) + footer(settings, signup=False)
    posted += each(targets(settings, state), lambda chat: bot.photo(chat, png, text))
    if keep:
        try:
            folder, name = keep / now.date().isoformat(), f"telegram-poster-{('morning', 'night')[slot]}.png"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(png)
            with open(folder / "captions.txt", "a", encoding="utf-8") as f:  # one file a day, a caption per picture
                f.write(f"{name}\n{promo.instagram_caption(site, now.date(), offer)}\n\n\n")
        except OSError as e:  # the post is out: a full disk must not stop the rest
            posted.append(f"poster not saved: {e}")
    posted.append(f"exams poster {key}" + (f" (free places left {left})" if offer else "")
                  + (f" with daily GATE mock {daily_test.slug}" if daily_test else ""))
    if slot == 1 and now.weekday() == 6:  # Sunday night: the week's top scorers (real results only)
        if users is None:
            from app.auth.csv_store import CsvUserStore
            users = CsvUserStore(settings.users_csv_path)
        rows = weekly_toppers(db, users, clock.now())
        if rows:
            posted += each(targets(settings, state), lambda chat: bot.message(chat, toppers_post(rows, settings)))
            posted.append(f"weekly top scorers ({len(rows)})")
    state["promo_slots"] = (state.get("promo_slots", []) + [key])[-20:]
    return posted


def clear_old(folder: Path, today: date) -> list[str]:
    """Delete the day folders (named YYYY-MM-DD) that are five days old or more; anything else in there stays."""
    removed = []
    for p in sorted(folder.glob("????-??-??")):
        try:
            if p.is_dir() and not p.is_symlink() and date.fromisoformat(p.name) <= today - KEEP_SHARED:
                shutil.rmtree(p)
                removed.append(f"old folder deleted: {p.name}")
        except ValueError:  # not a date
            continue
        except OSError as e:
            removed.append(f"old folder {p.name} not deleted: {e}")
    return removed


def main(argv: list[str]) -> int:
    settings = get_settings()
    if not settings.telegram_bot_token:
        print("Telegram is not set up: put TELEGRAM_BOT_TOKEN (and TELEGRAM_CHATS) in backend/.env.")
        return 0
    bot = Telegram(settings.telegram_bot_token)
    cmd = argv[1] if len(argv) > 1 else "post"
    if cmd == "chats":
        me = bot.call("getMe")
        print(f"Bot: @{me['username']}")
        seen = {}
        for u in bot.call("getUpdates", allowed_updates=["message", "channel_post", "my_chat_member"]):
            for key in ("message", "channel_post", "my_chat_member"):
                chat = (u.get(key) or {}).get("chat")
                if chat and chat["type"] != "private":
                    seen[chat["id"]] = f"{chat['type']}: {chat.get('title')} {('@' + chat['username']) if chat.get('username') else ''}"
        for cid, what in seen.items():
            print(f"{cid}  {what}")
        for cid, title in load_state().get("groups", {}).items():
            print(f"{cid}  group (posting there): {title}")
        if not seen:
            print("No groups or channels yet: add the bot to your channel (as an administrator) or a group, post a "
                  "message there, then run this again.")
        return 0
    if not chats(settings):
        print("Set TELEGRAM_CHATS in backend/.env (run `python -m app.telegram chats` to find the ids).")
        return 1
    if cmd == "test":
        for chat in chats(settings):
            bot.message(chat, f"✅ {escape(settings.business_name)} bot is connected. {escape(settings.site_url)}")
            print("sent to", chat)
        return 0
    state = load_state()
    db = SessionLocal()
    try:
        try:
            found = discover_groups(bot, state)
        except (RuntimeError, httpx.HTTPError) as e:
            found = [f"could not check groups: {e}"]
        posted = found + (post_promo(db, settings, bot, state, keep=SHARED_DIR) if cmd == "promo" else run(db, settings, bot, state))
        if cmd == "promo":
            posted += clear_old(SHARED_DIR, clock.now().astimezone(practice.IST).date())
    finally:
        db.close()
        save_state(state)
    print(f"{clock.now():%Y-%m-%d %H:%M} posted: {', '.join(posted) or 'nothing new'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
