"""The monthly reminder: on the first Sunday of a month, students who have not used the site for a week get this
short email, with a poster of their exam, in place of that Sunday's weekly email (app/weekly.py sends both).

The link that stops the weekly email stops this one too. To see one account's reminder without sending it:
`python -m app.weekly --to ADDRESS --reminder --print`.
"""
import html
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from io import BytesIO

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app import promo
from app.auth.csv_store import UserRecord
from app.core.config import Settings
from app.models import Examination, MockTest
from app.models.enums import MockTestKind, PublishStatus
from app.owner.stats import IST, last_seen, parse_iso

AWAY = timedelta(days=7)
KINDS = ((MockTestKind.FULL_LENGTH, "full mock"), (MockTestKind.PREVIOUS_YEAR, "previous-year paper"),
         (MockTestKind.TOPIC_WISE, "chapter test"))


def reminder_day(now: datetime) -> bool:
    """The job runs on Sundays: the one in the first seven days of the month (Indian date) is the first."""
    return now.astimezone(IST).day <= 7


def away(user: UserRecord, visits: dict[str, datetime], now: datetime) -> bool:
    last = last_seen(user, visits) or parse_iso(user.created_at)
    return last is not None and last < now - AWAY


@dataclass
class Reminder:
    user: UserRecord
    exam: Examination | None
    counts: list[tuple[int, str]]  # open tests of the exam: (12, "full mocks")


def collect(db: Session, user: UserRecord, exams: list[Examination], now: datetime) -> Reminder:
    """`exams`: the student's exams; the main one is used."""
    exam = next((e for e in exams if e.code == user.primary_exam), exams[0] if exams else None)
    if exam is None:
        return Reminder(user, None, [])
    found = dict(db.execute(select(MockTest.kind, func.count()).where(
        MockTest.examination_id == exam.id, MockTest.status == PublishStatus.PUBLISHED, MockTest.demo_of_id.is_(None),
        or_(MockTest.release_at.is_(None), MockTest.release_at <= now)).group_by(MockTest.kind)).all())
    return Reminder(user, exam, [(n, word + "s" * (n != 1)) for kind, word in KINDS if (n := found.get(kind, 0))])


def poster(exam: Examination, counts: list[tuple[int, str]], site: str, day: date) -> bytes:
    """A 1080x1080 JPEG in the style of the Telegram poster, for one exam and for someone who has an account."""
    from PIL import Image, ImageDraw
    w, pad = 1080, 72
    img = Image.new("RGB", (w, w), promo.DARK)
    d = ImageDraw.Draw(img)
    for y in range(w):
        d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * y / w) for a, b in zip(promo.DARK, promo.GREEN)))
    d.text((pad, 64), "AgriEngg", font=promo.font(promo.BLACK, 48), fill=promo.CREAM)
    d.text((pad, 128), "Mock tests for agricultural engineering exams", font=promo.font(promo.REGULAR, 28),
           fill=(200, 220, 200))
    d.text((pad, 226), exam.short_name, font=promo.fit(d, exam.short_name, promo.BLACK, 120, w - 2 * pad),
           fill=(255, 255, 255))
    known = next((f for f in promo.FEATURED if f.code == exam.code), None)
    status = promo.when(known, day) if known else ""
    d.text((pad, 386), status, font=promo.fit(d, status, promo.BOLD, 40, w - 2 * pad), fill=promo.GOLD)
    y = 476
    for n, word in counts:
        d.rounded_rectangle([pad, y, w - pad, y + 108], radius=26, fill=promo.CREAM)
        number = f"{n:,}"
        d.text((pad + 36, y + 20), number, font=promo.font(promo.BLACK, 50), fill=promo.GREEN)
        d.text((pad + 226, y + 30), word, font=promo.font(promo.BOLD, 40), fill=promo.INK)
        y += 126
    d.rounded_rectangle([pad, w - 164, w - pad, w - 72], radius=46, fill=(255, 255, 255))
    cta = f"START A TEST  ·  {site}"
    f = promo.fit(d, cta, promo.BLACK, 44, w - 2 * pad - 60)
    d.text(((w - d.textlength(cta, font=f)) / 2, w - 118), cta, font=f, fill=promo.GREEN, anchor="lm")
    out = BytesIO()
    img.save(out, "JPEG", quality=85, optimize=True)
    return out.getvalue()


def message(settings: Settings, r: Reminder, now: datetime) -> EmailMessage:
    from app.weekly import _first_name, new_message, unsubscribe_links
    site, u = settings.site_url.rstrip("/"), r.user
    off, _ = unsubscribe_links(settings, u.id)
    name = r.exam.short_name if r.exam else ""
    page = f"{site}/mock-tests/{r.exam.code}" if r.exam else f"{site}/mock-tests"
    have = " and ".join(filter(None, (", ".join(f"{n:,} {w}" for n, w in r.counts[:-1]),
                                      "".join(f"{n:,} {w}" for n, w in r.counts[-1:]))))
    tests = f"{name} tests" if name else "tests"
    lines = [f"We have not seen you for some days. Your {tests} are waiting for you."]
    if have:
        lines.append(f"You will find {have}. Each one shows your score and the solutions.")
    lines.append("Short of time? Start with one chapter test." if any("chapter" in w for _, w in r.counts)
                 else "Start with one test today.")
    button = f"Open {name} tests" if name else "Open the tests"
    foot = f"We send this reminder once a month at most, when you have not visited {site} for a week."

    msg = new_message(settings, u, f"{_first_name(u.name)}, your {tests} are waiting")
    msg.set_content("\n\n".join([f"Hi {_first_name(u.name)},", *lines, f"{button}: {page}",
                                 f"— {settings.business_name}", f"{foot} Stop our reminder and weekly emails: {off}"]))
    e = html.escape
    picture = (f"<p><a href='{e(page)}'><img src='cid:poster' width='320' alt='{e(name)} tests' "
               "style='width:320px;max-width:100%;height:auto;border-radius:12px'></a></p>") if r.exam and r.counts else ""
    msg.add_alternative(
        "<!DOCTYPE html><html><body style='font-family:Arial,sans-serif;color:#1f2a1f;line-height:1.5'>"
        f"<p>Hi {e(_first_name(u.name))},</p>" + "".join(f"<p>{e(x)}</p>" for x in lines)
        + f"<p><a href='{e(page)}' style='display:inline-block;background:#2f6b3a;color:#fff;text-decoration:none;"
        f"font-weight:bold;padding:12px 22px;border-radius:8px'>{e(button)}</a></p>{picture}"
        f"<p>— {e(settings.business_name)}</p><p style='color:#6b756b;font-size:12px'>{e(foot)} "
        f"<a href='{e(off)}' style='color:#6b756b'>Stop our reminder and weekly emails</a>.</p></body></html>",
        subtype="html")
    if picture:
        msg.get_payload()[1].add_related(
            poster(r.exam, r.counts, site.split("//")[-1], now.astimezone(IST).date()), "image", "jpeg", cid="<poster>",
            filename="poster.jpg", disposition="inline")
    return msg
