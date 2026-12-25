"""Telegram posts: the site's own bot shares the daily quiz, a free-test poster twice a day (TELEGRAM_PROMO=true,
see app/promo.py), approved exam notices and newly opened full mocks.

The bot posts only where it has been added: the site's own channel (bot made an administrator) and groups whose
admins added it. Nothing is ever sent to people one by one. Set in backend/.env (never in the repo):

    TELEGRAM_BOT_TOKEN=<the token @BotFather gives>
    TELEGRAM_CHATS=@yourchannel,-1001234567890     (channel usernames or chat ids, comma-separated)

Run once a day (a LaunchAgent at 8:00 on the Mac, or cron on a server):
    python -m app.telegram            post what is new (each thing once: state in data/telegram_state.json)
    python -m app.telegram chats      list the groups and channels the bot has been added to, with their ids
    python -m app.telegram test       send a short test message to every chat
    python -m app.telegram promo      the free-test poster (a LaunchAgent at 10:00 and 21:00; TELEGRAM_PROMO=true)
"""
import json
import re
import unicodedata
import sys
from datetime import datetime, timedelta
from html import escape
from pathlib import Path

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import practice, promo
from app.core import clock
from app.core.config import Settings, get_settings
from app.core.db import SessionLocal
from app.models import Examination, MockTest, Question
from app.models.enums import MockTestKind, PublishStatus
from app.models.notices import ExamNotice

API = "https://api.telegram.org/bot{token}/{method}"
STATE_FILE = Path("data/telegram_state.json")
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


def notice_path(n: ExamNotice) -> str:
    """The notice's page on the site (same rule as the website's noticePath)."""
    words = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", n.title.lower())).strip("-")[:70].rstrip("-")
    return f"/notices/{n.id}" + (f"-{words}" if words else "")


def new_notices(db: Session, since: datetime) -> list[ExamNotice]:
    return list(db.scalars(select(ExamNotice).where(ExamNotice.status == "approved", ExamNotice.decided_at > since)
                           .order_by(ExamNotice.decided_at)))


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
    return [c.strip() for c in settings.telegram_chats.split(",") if c.strip()]


def run(db: Session, settings: Settings, bot: Telegram, state: dict) -> list[str]:
    """Post what is new to every chat; returns what was posted. `state` is updated in place."""
    now = clock.now()
    since = datetime.fromisoformat(state["last_run"]) if state.get("last_run") else now - timedelta(days=1)
    posted: list[str] = []
    targets = chats(settings)

    day = practice.today()
    if state.get("quiz_day") != day.isoformat():
        poll, size = daily_quiz_post(db, day)
        for chat in targets:
            if poll:
                bot.quiz(chat, *poll)
            bot.message(chat, f"🧠 <b>Today's quiz</b>: {size} previous-year questions with worked solutions, free.\n"
                              f"{escape(link(settings, '/daily-quiz', 'quiz'))}")
        state["quiz_day"] = day.isoformat()
        posted.append(f"daily quiz {day} ({'poll + link' if poll else 'link only'})")

    for n in new_notices(db, since):
        exam = f"[{escape(n.exam_code.replace('_', ' '))}] " if n.exam_code else ""
        text = (f"📢 <b>Exam notice</b> {exam}{escape(n.title)}\nOfficial: {escape(n.url)}\n"
                f"Details: {escape(link(settings, notice_path(n), 'notice'))}")
        for chat in targets:
            bot.message(chat, text)
        posted.append(f"notice {n.id}")

    for t, exam in opened_mocks(db, since, now):
        text = (f"🆕 <b>New full mock open</b>: {escape(t.title)} ({escape(exam)})\n"
                f"{escape(link(settings, f'/student/tests/{t.slug}', 'mock'))}")
        for chat in targets:
            bot.message(chat, text)
        posted.append(f"mock {t.slug}")

    state["last_run"] = now.isoformat()
    return posted


def post_promo(db: Session, settings: Settings, bot: Telegram, state: dict, slot: int | None = None) -> list[str]:
    """The free-test poster: twice a day (slot 0 = the 10:00 run, 1 = the 21:00 run), a different exam each time.
    Each slot posts once; a run the Mac missed while asleep posts for the slot of the hour it runs at."""
    now = clock.now().astimezone(practice.IST)
    slot = (0 if now.hour < 15 else 1) if slot is None else slot
    key = f"{now.date().isoformat()}/{slot}"
    if not settings.telegram_promo or key in state.get("promo_slots", []):
        return []
    post = promo.pick(db, now.date(), slot)
    posted = []
    if post:
        png = promo.poster(post, settings.site_url.split("//")[-1].rstrip("/"))
        text = promo.caption(post, lambda path, campaign: link(settings, path, campaign))
        for chat in chats(settings):
            bot.photo(chat, png, text)
        posted.append(f"free test poster {key} {post.exam.code} {post.test.slug}")
    state["promo_slots"] = (state.get("promo_slots", []) + [key])[-20:]
    return posted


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
        posted = post_promo(db, settings, bot, state) if cmd == "promo" else run(db, settings, bot, state)
    finally:
        db.close()
        save_state(state)
    print(f"{clock.now():%Y-%m-%d %H:%M} posted: {', '.join(posted) or 'nothing new'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
