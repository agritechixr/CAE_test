"""The daily free-test post for Telegram: a poster (PNG) and its caption.

Each day one exam is featured in turn (GATE AG, CWC, ICAR T-3/T-4, BPSC AE): one of its free full mocks or
previous-year papers, with the exam's date. The caption also links the other exams' free tests. An exam whose
date has passed drops out by itself. Edit FEATURED when dates are announced.

    python -m app.promo [YYYY-MM-DD]      write that day's poster to data/promo/ and print the caption (no posting)
"""
import sys
from dataclasses import dataclass
from datetime import date
from html import escape
from io import BytesIO
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Examination, MockTest, MockTestQuestion, MockTestSection
from app.models.enums import MockTestKind, PublishStatus


@dataclass(frozen=True)
class Featured:
    code: str
    short: str            # big on the poster
    name: str             # small, under it
    exam_on: date | None  # the exam day, when announced: a countdown, and the exam drops out after it
    status: str           # shown when there is no date yet


FEATURED = [
    Featured("GATE_AG", "GATE AG", "GATE Agricultural Engineering", None, "Exam in February 2027"),
    Featured("CWC_MT_TECH", "CWC AM", "Central Warehousing Corporation · Assistant Manager (Technical)",
             date(2026, 12, 29), ""),
    Featured("ICAR_T3_T4", "ICAR T-3/T-4", "ICAR Technical Assistant / Senior Technical Assistant", None,
             "Applications closed · exam coming up"),
    Featured("BPSC_AE", "BPSC AE", "Bihar Agriculture Service · Agricultural Engineering", None,
             "Applications closed · exam coming up"),
]

KIND_LABEL = {MockTestKind.FULL_LENGTH: "Full-length mock test", MockTestKind.PREVIOUS_YEAR: "Previous-year paper"}


@dataclass
class FreeTest:
    slug: str
    title: str
    kind: MockTestKind
    questions: int
    minutes: int


@dataclass
class Post:
    exam: Featured
    test: FreeTest
    others: list[Featured]
    day: date


def when(f: Featured, day: date) -> str:
    """'Exam on 29 Dec · 4 days left', 'Exam today', or the status line."""
    if f.exam_on is None:
        return f.status
    left = (f.exam_on - day).days
    on = f"{f.exam_on.day} {f.exam_on:%b}"
    return "Exam today · all the best!" if left == 0 else f"Exam on {on} · {left} day{'s' if left != 1 else ''} left"


def free_tests(db: Session, code: str) -> list[FreeTest]:
    """The exam's free full mocks and previous-year papers, oldest first (a steady order to rotate through)."""
    rows = db.execute(
        select(MockTest).join(Examination, Examination.id == MockTest.examination_id)
        .where(Examination.code == code, Examination.is_active, MockTest.status == PublishStatus.PUBLISHED,
               MockTest.is_free, MockTest.kind.in_(list(KIND_LABEL)))
        .order_by(MockTest.id)).scalars().all()
    out = []
    for t in rows:
        n = db.scalar(select(func.count(MockTestQuestion.id)).join(MockTestSection)
                      .where(MockTestSection.mock_test_id == t.id))
        out.append(FreeTest(t.slug, t.title, t.kind, int(n or 0), t.duration_minutes))
    return out


def pick(db: Session, day: date) -> Post | None:
    """The day's exam (in turn among those still to come that have a free test) and its free test (in turn too)."""
    live = [(f, tests) for f in FEATURED if f.exam_on is None or f.exam_on >= day
            for tests in [free_tests(db, f.code)] if tests]
    if not live:
        return None
    n = day.toordinal()
    exam, tests = live[n % len(live)]
    test = tests[(n // len(live)) % len(tests)]
    return Post(exam, test, [f for f, _ in live if f is not exam], day)


def caption(post: Post, link) -> str:
    """Telegram HTML caption (under 1024 characters). `link(path, campaign)` makes a tracked site link."""
    t, f = post.test, post.exam
    lines = [f"🎯 <b>Free {escape(f.short)} test today</b>",
             f"{escape(t.title)}",
             f"{t.questions} questions · {t.minutes} min · answers, solutions and your rank",
             f"👉 Start free: {escape(link(f'/student/tests/{t.slug}', 'promo'))}",
             f"⏳ {escape(when(f, post.day))}"]
    if post.others:
        lines += ["", "<b>Also free:</b>"]
        lines += [f"• {escape(o.short)} ({escape(when(o, post.day))}): {escape(link(f'/mock-tests/{o.code}', 'promo'))}"
                  for o in post.others]
    lines += ["", "📢 Share with friends preparing for these exams."]
    return "\n".join(lines)[:1024]


# ---------------- the poster ----------------

FONT_DIRS = ["/System/Library/Fonts/Supplemental", "/Library/Fonts", "/usr/share/fonts/truetype/dejavu",
             "/usr/share/fonts/truetype/liberation", "/usr/share/fonts/dejavu"]
BOLD = ["Arial Bold.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"]
BLACK = ["Arial Black.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"]
REGULAR = ["Arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"]

GREEN, DARK, CREAM, GOLD, INK = (47, 107, 58), (24, 60, 32), (247, 244, 234), (245, 197, 66), (30, 36, 32)


def font(names: list[str], size: int):
    from PIL import ImageFont
    for d in FONT_DIRS:
        for n in names:
            if Path(d, n).exists():
                return ImageFont.truetype(str(Path(d, n)), size)
    return ImageFont.load_default(size)


def wrap(draw, text: str, f, width: int, max_lines: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if draw.textlength(trial, font=f) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while draw.textlength(lines[-1] + "…", font=f) > width:
            lines[-1] = lines[-1].rsplit(" ", 1)[0]
        lines[-1] += "…"
    return lines


def fit(draw, text: str, names: list[str], size: int, width: int):
    f = font(names, size)
    while draw.textlength(text, font=f) > width and size > 30:
        size -= 6
        f = font(names, size)
    return f


def poster(post: Post, site: str) -> bytes:
    """A 1080×1080 PNG: brand, DAILY FREE TEST, the exam, the test, the exam date and the site address."""
    from PIL import Image, ImageDraw
    W = 1080
    img = Image.new("RGB", (W, W), DARK)
    d = ImageDraw.Draw(img)
    for y in range(W):  # dark to brand green, top to bottom
        k = y / W
        d.line([(0, y), (W, y)], fill=tuple(int(DARK[i] + (GREEN[i] - DARK[i]) * k) for i in range(3)))
    for cx, cy, r in ((980, 120, 260), (90, 1000, 200), (1040, 760, 120)):  # soft circles
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(72, 130, 82), width=3)
    pad = 72

    # brand and the ribbon
    d.text((pad, 64), "AgriEngg", font=font(BLACK, 48), fill=CREAM)
    d.text((pad, 128), "Mock tests for agricultural engineering exams", font=font(REGULAR, 26), fill=(200, 220, 200))
    rib = "DAILY FREE TEST"
    rf = font(BLACK, 34)
    rw = d.textlength(rib, font=rf)
    d.rounded_rectangle([W - pad - rw - 48, 64, W - pad, 124], radius=30, fill=GOLD)
    d.text((W - pad - rw - 24, 74), rib, font=rf, fill=INK)

    # the exam
    ef = fit(d, post.exam.short, BLACK, 150, W - 2 * pad)
    d.text((pad, 210), post.exam.short, font=ef, fill=(255, 255, 255))
    nf = font(REGULAR, 32)
    y = 210 + ef.size + 30
    for line in wrap(d, post.exam.name, nf, W - 2 * pad, 2):
        d.text((pad, y), line, font=nf, fill=(215, 232, 215))
        y += 42

    # the test card
    top = max(y + 30, 500)
    d.rounded_rectangle([pad, top, W - pad, top + 300], radius=28, fill=CREAM)
    kf = font(BOLD, 28)
    d.text((pad + 40, top + 32), KIND_LABEL.get(post.test.kind, "Free test").upper(), font=kf, fill=GREEN)
    tf = font(BOLD, 44)
    text = post.test.title
    if len(wrap(d, text, tf, W - 2 * pad - 80, 3)) > 2:  # too long: drop the exam's name, already big above
        for prefix in (post.exam.short, "ICAR T-3/T-4", "CWC Assistant Manager (Technical)"):
            if text.startswith(prefix + " "):
                text = text[len(prefix) + 1:]
                text = text[0].upper() + text[1:]
                break
    title = wrap(d, text, tf, W - 2 * pad - 80, 2)
    ty = top + 78 + (28 if len(title) == 1 else 0)
    for line in title:
        d.text((pad + 40, ty), line, font=tf, fill=INK)
        ty += 56
    d.text((pad + 40, top + 232), f"{post.test.questions} questions  ·  {post.test.minutes} min  ·  solutions + rank",
           font=font(REGULAR, 30), fill=(70, 80, 72))

    # exam date
    wf = font(BOLD, 38)
    label = when(post.exam, post.day)
    if post.exam.exam_on:  # a countdown: as a gold pill
        lw = d.textlength(label, font=wf)
        d.rounded_rectangle([pad, top + 326, pad + lw + 48, top + 386], radius=30, fill=GOLD)
        d.text((pad + 24, top + 334), label, font=wf, fill=INK)
    else:
        d.text((pad, top + 336), label, font=wf, fill=GOLD)

    # call to action
    cy = W - 150
    d.rounded_rectangle([pad, cy, W - pad, cy + 92], radius=46, fill=(255, 255, 255))
    cta = f"FREE  ·  {site}"
    cf = fit(d, cta, BLACK, 44, W - 2 * pad - 60)
    d.text(((W - d.textlength(cta, font=cf)) / 2, cy + (92 - cf.size) / 2 - 4), cta, font=cf, fill=GREEN)

    out = BytesIO()
    img.save(out, "PNG", optimize=True)
    return out.getvalue()


def main(argv: list[str]) -> int:
    from app.core.config import get_settings
    from app.core.db import SessionLocal
    from app.telegram import link
    settings = get_settings()
    day = date.fromisoformat(argv[1]) if len(argv) > 1 else date.today()
    db = SessionLocal()
    try:
        post = pick(db, day)
    finally:
        db.close()
    if post is None:
        print("No free test to feature.")
        return 1
    site = settings.site_url.split("//")[-1].rstrip("/")
    path = Path("data/promo") / f"poster-{day}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(poster(post, site))
    print(path.resolve())
    print(caption(post, lambda p, c: link(settings, p, c)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
