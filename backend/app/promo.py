"""The free-test post for Telegram: a poster (PNG) and its caption.

Twice a day (10:00 and 20:00) one combined poster of the exams in POSTER_EXAMS, each with
its month or status and what is on the site, and, while places are left, "free for the first 100 students" at the
top. The caption links each exam and, in the morning, today's free GATE AG mock. Once an exam's last day has
passed, it says "Exam over · start early for the next one" instead of the month, by itself. Edit FEATURED when new
dates are announced. (The single-exam poster below is kept for the tests and one-off use; it is no longer posted.)

    python -m app.promo [YYYY-MM-DD]      write that day's poster to data/promo/ and print the caption (no posting)
"""
import sys
from dataclasses import dataclass
from datetime import date
from html import escape
from urllib.parse import quote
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
    exam_on: date | None  # the last exam day, when known: shown as its month only; after it, "next exam" instead
    status: str           # shown when there is no date yet
    covers: tuple[tuple[str, str], ...] = ()  # what is on the site, as rows: ("Paper II", "Agriculture · …")
    apply_by: date | None = None  # last day to apply: shown until then, the status after it


FEATURED = [
    Featured("GATE_AG", "GATE AG", "GATE Agricultural Engineering", date(2027, 2, 28), "",
             (("Tests", "Previous-year papers · full mocks · chapter-wise tests"),)),
    Featured("CWC_MT_TECH", "CWC AM", "Central Warehousing Corporation · Assistant Manager (Technical)",
             date(2026, 12, 29), "", (("Tests", "Full mocks · General Awareness · chapter-wise tests"),)),
    Featured("ICAR_T3_T4", "ICAR T-3/T-4", "ICAR Technical Assistant / Senior Technical Assistant", None,
             "Applications closed · exam coming up",
             (("Paper I", "Prelims: full-length mocks"),
              ("Paper II", "Mains, every subject: Agriculture · Agricultural Engineering · Animal Science · "
                           "Fisheries Science · Home Science"))),
    Featured("BPSC_AE", "BPSC AE", "Bihar Agriculture Service · Agricultural Engineering", None,
             "Applications closed · exam coming up",
             (("Paper 1", "Soil and water, irrigation, hydrology, surveying"),
              ("Paper 2", "Farm machinery, food and dairy processing"),
              ("Also", "General Hindi and chapter-wise tests")),
             apply_by=date(2027, 1, 12)),  # advertisement 17/2026
    Featured("UPSSSC_JE_AG", "UPSSSC JE", "UPSSSC Junior Engineer (Agriculture)", date(2027, 1, 10), "",
             (("Tests", "Practice tests · chapter-wise tests"),)),
    Featured("MPESB_G3_AE", "MPESB Sub Engineer", "MPESB Group-3 · Agricultural Engineering (Paper J)", None,
             "Exam date not confirmed",  # the rulebook still gives the old date
             (("Tests", "Full mocks · chapter-wise tests"),)),
    Featured("NSC_DT_AE", "NSC Diploma Trainee", "National Seeds Corporation · Agricultural Engineering",
             date(2027, 2, 21), "", (("Tests", "Full mocks · chapter-wise tests"),),
             apply_by=date(2027, 1, 8)),  # RECTT/2/NSC/2026; the exam date is tentative
    Featured("OICL_AO_AG", "OICL AO", "Oriental Insurance · Administrative Officer (Agriculture Specialist)", None,
             "Prelims January · Mains March 2027",  # both tentative
             (("Tests", "Prelims and Mains full mocks · chapter-wise tests"),), apply_by=date(2027, 1, 12)),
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


DONE = "Exam over · start early for the next one"


def over(f: Featured, day: date) -> bool:
    return f.exam_on is not None and day > f.exam_on


def when(f: Featured, day: date) -> str:
    """'Exam in December 2026' (the month only, never the day); once it is over, DONE; else the status line."""
    if f.apply_by is not None and day <= f.apply_by:
        return f"Apply by {f.apply_by.day} {f.apply_by:%B %Y}"
    if f.exam_on is None:
        return f.status
    return DONE if over(f, day) else f"Exam in {f.exam_on:%B %Y}"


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


def pick(db: Session, day: date, slot: int = 0, skip: tuple[str, ...] = ()) -> Post | None:
    """The exam for this post (in turn among those still to come that have a free test) and its free test (in turn
    too). Two posts a day (slot 0 morning, 1 night) feature different exams."""
    live = [(f, tests) for f in FEATURED if f.code not in skip
            for tests in [free_tests(db, f.code)] if tests]
    if not live:
        return None
    n = day.toordinal() * 2 + slot
    exam, tests = live[n % len(live)]
    test = tests[(n // len(live)) % len(tests)]
    return Post(exam, test, [f for f, _ in live if f is not exam], day)


def visible_length(html: str) -> int:
    """Length as Telegram counts a caption: without tags, with entities as one character."""
    import re
    from html import unescape
    return len(unescape(re.sub(r"<[^>]+>", "", html)))


def signup_path(slug: str) -> str:
    """Sign-up page that opens the test straight after (an account already signed in goes straight to the test)."""
    return "/signup?next=" + quote(f"/student/tests/{slug}", safe="")


def caption(post: Post, link, covers: bool = True) -> str:
    """Telegram HTML caption (under 1024 characters). `link(path, campaign)` makes a tracked site link."""
    t, f = post.test, post.exam
    lines = [f"🎯 <b>Free {escape(f.short)} test today</b>",
             f"{escape(t.title)}",
             f"{t.questions} questions · {t.minutes} min · answers, solutions and your rank",
             f"👉 Sign up free and start (1 minute): {escape(link(signup_path(t.slug), 'promo'))}",
             f"{'📚' if over(f, post.day) else '⏳'} {escape(when(f, post.day))}"]
    if f.covers and covers:
        lines += ["", "<b>On the site:</b>"] + [f"✅ <b>{escape(a)}</b>: {escape(b)}" for a, b in f.covers]
    if post.others:
        names = " · ".join(escape(o.short) for o in post.others)
        lines += ["", f"<b>Also free:</b> {names}", f"👉 {escape(link('/mock-tests', 'promo'))}"]
    lines += ["", "📢 Share with friends preparing for these exams."]
    text = "\n".join(lines)
    if visible_length(text) > 1024:  # Telegram's caption limit: leave out the list of what is on the site
        return caption(Post(post.exam, post.test, post.others, post.day), link, covers=False)
    return text


def daily_mock_post(test, questions: int, day: date) -> Post:
    """Today's free GATE AG mock (app/mocktests/daily.py) as a Post for the poster."""
    gate = next(f for f in FEATURED if f.code == "GATE_AG")
    return Post(gate, FreeTest(test.slug, test.title, test.kind, questions, test.duration_minutes), [], day)


DAILY_RIBBON, DAILY_STATUS = "FREE TODAY ONLY", "Open 10 AM to midnight · a new mock tomorrow"


def daily_caption(post: Post, link) -> str:
    t = post.test
    return "\n".join([
        "🆓 <b>Today's free GATE AG mock is open</b>, 10 AM to midnight",
        escape(t.title),
        f"{t.questions} questions · {t.minutes} min · score, solutions and your all-India rank",
        f"👉 Sign up free (or log in) and start: {escape(link(signup_path(t.slug), 'dailymock'))}",
        "Tomorrow at 10 AM: a new one.",
        "", "📢 Share with friends preparing for GATE AG."])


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


def poster(post: Post, site: str, ribbon: str = "DAILY FREE TEST", status: str | None = None) -> bytes:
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
    rib = ribbon
    rf = font(BLACK, 34)
    rw = d.textlength(rib, font=rf)
    d.rounded_rectangle([W - pad - rw - 48, 64, W - pad, 124], radius=30, fill=GOLD)
    d.text((W - pad - rw - 24, 74), rib, font=rf, fill=INK)

    def content(d, y0: float) -> float:
        """The exam, what is on the site, the test card and the exam month, from y0; returns where it ends."""
        # the exam
        ef = fit(d, post.exam.short, BLACK, 124, W - 2 * pad)
        d.text((pad, y0), post.exam.short, font=ef, fill=(255, 255, 255))
        nf = font(REGULAR, 30)
        y = y0 + ef.size + 22
        for line in wrap(d, post.exam.name, nf, W - 2 * pad, 2):
            d.text((pad, y), line, font=nf, fill=(215, 232, 215))
            y += 40

        # what is on the site: "Paper I  Prelims: full-length mocks"
        y += 18
        lf, cf_ = font(BOLD, 29), font(REGULAR, 29)
        col = pad + max((d.textlength(a, font=lf) for a, _ in post.exam.covers), default=0) + 28
        for label, text in post.exam.covers:
            d.ellipse([pad, y + 11, pad + 12, y + 23], fill=GOLD)
            d.text((pad + 24, y), label, font=lf, fill=GOLD)
            for line in wrap(d, text, cf_, W - pad - col - 24, 2):
                d.text((col + 24, y), line, font=cf_, fill=(255, 255, 255))
                y += 38
            y += 8

        # the test card
        top = y + 18
        d.rounded_rectangle([pad, top, W - pad, top + 236], radius=28, fill=CREAM)
        kf = font(BOLD, 26)
        d.text((pad + 40, top + 26), ("FREE TODAY · " + KIND_LABEL.get(post.test.kind, "Free test")).upper(), font=kf, fill=GREEN)
        tf = font(BOLD, 40)
        text = post.test.title
        if len(wrap(d, text, tf, W - 2 * pad - 80, 3)) > 2:  # too long: drop the exam's name, already big above
            for prefix in (post.exam.short, "ICAR T-3/T-4", "CWC Assistant Manager (Technical)"):
                if text.startswith(prefix + " "):
                    text = text[len(prefix) + 1:]
                    text = text[0].upper() + text[1:]
                    break
        title = wrap(d, text, tf, W - 2 * pad - 80, 2)
        ty = top + 68 + (24 if len(title) == 1 else 0)
        for line in title:
            d.text((pad + 40, ty), line, font=tf, fill=INK)
            ty += 50
        d.text((pad + 40, top + 182), f"{post.test.questions} questions  ·  {post.test.minutes} min  ·  solutions + rank",
               font=font(REGULAR, 28), fill=(70, 80, 72))

        # exam month or status
        d.text((pad, top + 258), status or when(post.exam, post.day), font=font(BOLD, 36), fill=GOLD)
        return top + 300

    # centred between the header and the button: measure on a scratch image, then draw
    scratch = ImageDraw.Draw(Image.new("RGB", (W, W)))
    height = content(scratch, 0)
    content(d, 180 + max(0, (W - 170 - 180 - height) / 2))

    # call to action
    cy = W - 150
    d.rounded_rectangle([pad, cy, W - pad, cy + 92], radius=46, fill=(255, 255, 255))
    cta = f"SIGN UP FREE  ·  {site}"
    cf = fit(d, cta, BLACK, 44, W - 2 * pad - 60)
    d.text(((W - d.textlength(cta, font=cf)) / 2, cy + (92 - cf.size) / 2 - 4), cta, font=cf, fill=GREEN)

    out = BytesIO()
    img.save(out, "PNG", optimize=True)
    return out.getvalue()


ALL_LINES = {  # one line per exam on the combined poster: what is on the site
    "GATE_AG": "PYQs · full mocks · a free full mock every day",
    "CWC_MT_TECH": "Full mocks · General Awareness · chapter-wise tests",
    "ICAR_T3_T4": "Paper I + Paper II (all 5 subjects) · chapter-wise",
    "BPSC_AE": "Paper 1 + Paper 2 + General Hindi · chapter-wise",
    "UPSSSC_JE_AG": "Practice tests · chapter-wise",
    "MPESB_G3_AE": "Full mocks: general + engineering · chapter-wise",
    "NSC_DT_AE": "Full mocks: engineering + aptitude · chapter-wise",
    "OICL_AO_AG": "Full mocks: Prelims + Mains · chapter-wise",
}

# The exams on the combined poster, the only poster posted now (morning and night): no single-exam posters.
POSTER_EXAMS = ("GATE_AG", "ICAR_T3_T4", "BPSC_AE", "UPSSSC_JE_AG", "MPESB_G3_AE", "NSC_DT_AE",
                "OICL_AO_AG")


@dataclass
class Early:
    """Free for the first students (app/commerce/early.py): places left of total."""
    left: int
    total: int


def places(early: Early) -> str:
    if early.left >= early.total:
        return f"{early.total} places · first come, first served"
    return f"Only {early.left} of {early.total} places left"


def poster_exams() -> list[Featured]:
    return [f for code in POSTER_EXAMS for f in FEATURED if f.code == code]


@dataclass(frozen=True)
class Theme:
    """The colours of one day's poster. Text on the background is light; the exam cards are light with dark text."""
    name: str
    dark: tuple       # background, top
    light: tuple      # background, bottom
    accent: tuple     # ribbon, headline, pill (on the dark background)
    card: tuple       # exam cards
    title: tuple      # exam names on the cards, and the sign-up button text
    state: tuple      # month or status on the cards
    soft: tuple       # smaller text on the background


THEMES = [
    Theme("forest", (24, 60, 32), (47, 107, 58), (245, 197, 66), (247, 244, 234), (47, 107, 58), (150, 110, 20), (215, 232, 215)),
    Theme("ocean", (16, 36, 72), (34, 82, 148), (255, 196, 61), (244, 247, 252), (26, 66, 134), (166, 104, 8), (212, 226, 246)),
    Theme("maroon", (70, 14, 30), (136, 34, 54), (255, 206, 92), (252, 244, 240), (132, 28, 48), (160, 100, 10), (246, 218, 222)),
    Theme("teal", (8, 58, 60), (18, 116, 114), (255, 176, 74), (240, 250, 248), (10, 96, 94), (176, 92, 8), (206, 238, 234)),
    Theme("purple", (42, 20, 78), (88, 50, 146), (250, 202, 82), (246, 242, 252), (78, 40, 136), (156, 100, 10), (226, 216, 246)),
    Theme("harvest", (68, 34, 12), (146, 78, 28), (255, 218, 116), (252, 246, 236), (132, 64, 16), (120, 90, 10), (246, 226, 204)),
    Theme("slate", (22, 26, 32), (50, 60, 70), (178, 228, 84), (245, 247, 240), (36, 104, 48), (120, 96, 10), (222, 228, 232)),
]
PATTERNS = ("rings", "dots", "stripes", "waves", "leaves", "hexagons", "rays")


def design(day: date, slot: int = 0) -> tuple[Theme, str]:
    """The day's colours (a new theme each day, the same for both posts) and its background pattern (different
    for the morning and the evening post), so the channel does not see the same picture every time."""
    n = day.toordinal()
    return THEMES[n % len(THEMES)], PATTERNS[(n * 3 + slot * 4) % len(PATTERNS)]


def _mix(a: tuple, b: tuple, k: float) -> tuple:
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def _background(img, t: Theme, pattern: str) -> None:
    """Gradient and a light pattern, kept to the edges and drawn faint, so the text on top stays easy to read."""
    import math
    from PIL import Image, ImageDraw
    W, H = img.size
    d = ImageDraw.Draw(img)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=_mix(t.dark, t.light, y / H))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(layer)
    ink, faint = (*_mix(t.light, (255, 255, 255), 0.35), 90), (*_mix(t.light, (255, 255, 255), 0.35), 45)
    if pattern == "rings":
        for cx, cy, r in ((1120, 20, 170), (1120, 20, 240), (60, 1290, 220), (60, 1290, 300)):
            g.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ink, width=3)
    elif pattern == "dots":
        for y in range(30, H, 44):
            for x in range(30, W, 44):
                if x > W - 330 and y < 330 or x < 330 and y > H - 330:
                    g.ellipse([x - 4, y - 4, x + 4, y + 4], fill=ink)
    elif pattern == "stripes":
        for k in range(-H, W, 46):
            g.line([(k, 0), (k + H, H)], fill=faint, width=14)
    elif pattern == "waves":
        for j in range(6):
            base = H - 60 - j * 34
            pts = [(x, base + 18 * math.sin(x / 90 + j)) for x in range(0, W + 10, 10)]
            g.line(pts, fill=ink, width=3)
        for j in range(3):
            pts = [(x, 30 + j * 30 + 14 * math.sin(x / 70 + j)) for x in range(W - 360, W + 10, 10)]
            g.line(pts, fill=ink, width=3)
    elif pattern == "leaves":
        def stalk(x0, y0, length, lean):
            top = (x0 + lean, y0 - length)
            g.line([(x0, y0), top], fill=ink, width=4)
            for i in range(1, 6):
                px, py = x0 + lean * i / 6, y0 - length * i / 6
                for side in (-1, 1):
                    g.ellipse([px + side * 22 - 16, py - 9, px + side * 22 + 16, py + 9], fill=ink)
        for i, x in enumerate(range(40, 300, 60)):
            stalk(x, H + 10, 150 + 20 * (i % 3), 20)
        for i, x in enumerate(range(W - 260, W, 60)):
            stalk(x, 250, 220 + 25 * (i % 2), -15)
    elif pattern == "hexagons":
        r = 38
        def hexagon(cx, cy):
            g.polygon([(cx + r * math.cos(math.pi / 3 * a + math.pi / 6), cy + r * math.sin(math.pi / 3 * a + math.pi / 6))
                       for a in range(6)], outline=ink, width=3)
        for row in range(5):
            for col in range(5 - row // 2):
                dx, dy = col * r * 1.75 + (row % 2) * r * 0.87, row * r * 1.5
                hexagon(W - 30 - dx, 10 + dy)  # top right
                hexagon(30 + dx, H - 10 - dy)  # bottom left
    elif pattern == "rays":
        for cx, cy, start in ((W, 0, 90), (0, H, 270)):
            for a in range(start, start + 91, 9):
                rad = math.radians(a)
                g.line([(cx, cy), (cx + 420 * math.cos(rad), cy + 420 * math.sin(rad))], fill=ink, width=8)
            g.ellipse([cx - 90, cy - 90, cx + 90, cy + 90], fill=ink)
    img.paste(Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB"))


def all_exams_poster(site: str, day: date, early: Early | None = None, slot: int = 0) -> bytes:
    """One 1080×1350 poster with a row for each of POSTER_EXAMS: its month or status and what is on
    the site; at the top, the free-for-the-first-students offer while places are left. Colours change each day and
    the background pattern each post (design())."""
    from PIL import Image, ImageDraw
    W, H, pad = 1080, 1350, 64
    t, pattern = design(day, slot)
    img = Image.new("RGB", (W, H), t.dark)
    _background(img, t, pattern)
    d = ImageDraw.Draw(img)
    d.text((pad, 56), "AgriEngg", font=font(BLACK, 46), fill=t.card)
    d.text((pad, 116), "Mock tests for agricultural engineering exams", font=font(REGULAR, 26), fill=t.soft)
    rib, rf = ("100% FREE" if early else "FREE MOCK TESTS"), font(BLACK, 32)
    rw = d.textlength(rib, font=rf)
    d.rounded_rectangle([W - pad - rw - 44, 56, W - pad, 112], radius=28, fill=t.accent)
    d.text((W - pad - rw - 22, 65), rib, font=rf, fill=INK)

    exams = poster_exams()
    if early:
        head = f"FREE for the first {early.total} students"
        d.text((pad, 180), head, font=fit(d, head, BLACK, 66, W - 2 * pad), fill=t.accent)
        d.text((pad, 268), "Every test of every exam · no payment", font=font(BOLD, 32),
               fill=(255, 255, 255))
        pill, pf = places(early), font(BOLD, 28)
        pw = d.textlength(pill, font=pf)
        d.rounded_rectangle([pad, 322, pad + pw + 44, 372], radius=25, outline=t.accent, width=3)
        d.text((pad + 22, 330), pill, font=pf, fill=t.accent)
        y = 404
    else:
        d.text((pad, 190), f"{len(exams)} exams. Real pattern.", font=font(BLACK, 66), fill=(255, 255, 255))
        d.text((pad, 282), "Score, solutions and your all-India rank", font=font(REGULAR, 32), fill=t.soft)
        y = 360
    # A short row for each exam: name and status on one line, what is on the site below. Seven rows or more are
    # made lower, so that the note and the sign-up button keep their place.
    card = min(120, (H - 136 - 70 - y) // len(exams))
    first, second = (38, 82) if card >= 116 else (31, 70)
    for f in exams:
        d.rounded_rectangle([pad, y, W - pad, y + card - 14], radius=24, fill=t.card)
        state, sf = when(f, day), font(BOLD, 26)
        sw = d.textlength(state, font=sf)
        d.text((W - pad - 30 - sw, y + first + 2), state, font=sf, fill=t.state, anchor="lm")
        d.text((pad + 30, y + first), f.short, font=fit(d, f.short, BLACK, 42, W - 2 * pad - 90 - sw), fill=t.title, anchor="lm")
        line = ALL_LINES.get(f.code, "")
        d.text((pad + 30, y + second), line, font=fit(d, line, REGULAR, 28, W - 2 * pad - 60), fill=INK, anchor="lm")
        y += card
    note = "Previous-year papers · full mocks · chapter-wise tests · solutions + rank"
    d.text(((W - d.textlength(note, font=font(REGULAR, 27))) / 2, y + 14), note, font=font(REGULAR, 27),
           fill=t.soft)

    cy = H - 136
    d.rounded_rectangle([pad, cy, W - pad, cy + 96], radius=48, fill=(255, 255, 255))
    cta = f"SIGN UP FREE  ·  {site}"
    cf = fit(d, cta, BLACK, 46, W - 2 * pad - 60)
    d.text(((W - d.textlength(cta, font=cf)) / 2, cy + (96 - cf.size) / 2 - 4), cta, font=cf, fill=t.title)
    out = BytesIO()
    img.save(out, "PNG", optimize=True)
    return out.getvalue()


def all_exams_caption(link, day: date, early: Early | None = None, daily_slug: str | None = None) -> str:
    """The combined poster's caption: the offer, each exam with its date or status, today's free GATE AG mock."""
    exams = poster_exams()
    if early:
        lines = [f"🎁 <b>FREE for the first {early.total} students</b>: every test of every exam. "
                 f"No payment.",
                 f"⏳ {escape(places(early))}.", ""]
    else:
        lines = [f"🎯 <b>Mock tests for {len(exams)} exams</b>", ""]
    for f in exams:
        state = when(f, day).removesuffix(" · exam coming up").removesuffix(DONE.removeprefix("Exam over"))
        # Telegram allows 1,024 characters under a picture
        lines.append(f"✅ <b>{escape(f.short)}</b>: {escape(state)}")
    lines += ["", f"👉 <b>Sign up free</b>: {escape(link('/signup', 'allexams').split('?')[0])}"]
    if daily_slug:
        lines += ["", f"🆓 <b>Today's free GATE AG full mock</b>, 10 AM to midnight: "
                      f"{escape(link(signup_path(daily_slug), 'dailymock'))}"]
    return "\n".join(lines)


INSTAGRAM_TAGS = "#GATEAG #BPSC #UPSSSC #MPESB #AgriculturalEngineering"  # Instagram allows five in a post


def instagram_caption(site: str, day: date, early: Early | None = None) -> str:
    """The combined poster's caption for Instagram: plain text, and no link (links in a caption do not open)."""
    exams = poster_exams()
    names = ", ".join(f.short for f in exams[:-1]) + f" and {exams[-1].short}"
    if early:
        lines = [f"🎁 FREE for the first {early.total} students!", f"Every test for {names}. No payment.",
                 f"⏳ {places(early)}."]
    else:
        lines = [f"🎯 Mock tests for {names}"]
    lines += [""] + [f"✅ {f.short}: {ALL_LINES.get(f.code, '')}" for f in exams]
    lines += ["", f"👉 Sign up free: {site}", "📢 Tag a friend who is preparing for these exams.", "", INSTAGRAM_TAGS]
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    from app.core.config import get_settings
    from app.core.db import SessionLocal
    from app.telegram import link
    settings = get_settings()
    day = date.fromisoformat(argv[1]) if len(argv) > 1 else date.today()
    from app.commerce import early as early_offer
    db = SessionLocal()
    try:
        total = settings.early_free_students
        left = early_offer.places_left(db, total) if total > 0 else 0
    finally:
        db.close()
    early = Early(left, total) if left else None
    site = settings.site_url.split("//")[-1].rstrip("/")
    path = Path("data/promo") / f"poster-{day}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(all_exams_poster(site, day, early))
    print(path.resolve())
    print(all_exams_caption(lambda p, c: link(settings, p, c), day, early))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
