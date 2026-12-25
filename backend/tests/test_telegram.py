"""Telegram posts: daily quiz poll, approved notices and opened full mocks, each posted once."""
from datetime import timedelta

import httpx

from app import telegram
from app.core.config import Settings
from app.models.notices import ExamNotice
from tests.test_mock_tests import admin, bank, build_test, publish, publish_question, tick  # noqa: F401  (fixtures)
from tests.test_practice import _pyqs


class FakeTelegram:
    def __init__(self):
        self.sent = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        import json
        method = request.url.path.rsplit("/", 1)[-1]
        self.sent.append((method, json.loads(request.content)))
        return httpx.Response(200, json={"ok": True, "result": {}})


def bot():
    fake = FakeTelegram()
    return fake, telegram.Telegram("123:abc", client=httpx.Client(transport=httpx.MockTransport(fake.handler)))


SETTINGS = Settings(telegram_bot_token="123:abc", telegram_chats="@agri_channel, -100200", site_url="https://site.example")


def test_daily_quiz_poll_goes_to_every_chat_once_a_day(admin, db, tick):
    _pyqs(admin, 6)
    fake, b = bot()
    state = {}
    posted = telegram.run(db, SETTINGS, b, state)
    assert posted and posted[0].startswith("daily quiz")
    polls = [p for m, p in fake.sent if m == "sendPoll"]
    assert {p["chat_id"] for p in polls} == {"@agri_channel", "-100200"}
    p = polls[0]
    assert p["type"] == "quiz" and p["question"].startswith("[GATE AG 2020] Old paper question")
    assert 0 <= p["correct_option_id"] < len(p["options"]) and p["explanation"]
    links = [p["text"] for m, p in fake.sent if m == "sendMessage"]
    assert all("https://site.example/daily-quiz?utm_source=telegram" in t for t in links)
    # the same day again: nothing new
    fake.sent.clear()
    assert telegram.run(db, SETTINGS, b, state) == [] and fake.sent == []
    # next day: a new quiz
    tick.advance(hours=24)
    assert telegram.run(db, SETTINGS, b, state)[0].startswith("daily quiz")


def test_formulas_and_long_questions_are_not_sent_as_polls(admin, db):
    assert telegram.plain("Find $x$ if $x^2=4$") is None
    assert telegram.plain("A **bold** word and `code`") == "A bold word and code"
    for i in range(6):
        publish_question(admin, stem=f"Solve $\\frac{{a}}{{b}}$ for flow {i}?", source="previous_year",
                         pyq_exam_code="GATE_AG", pyq_year=2020, pyq_reference=f"Q.{i}", solution="Because.")
    fake, b = bot()
    telegram.run(db, SETTINGS, b, {})
    assert not [m for m, _ in fake.sent if m == "sendPoll"]  # only the link is posted
    assert [m for m, _ in fake.sent] == ["sendMessage", "sendMessage"]


def test_approved_notices_and_opened_mocks_are_posted_once(bank, db, tick):
    fake, b = bot()
    state = {"quiz_day": telegram.practice.today().isoformat()}  # quiz already posted today
    telegram.run(db, SETTINGS, b, state)
    now = telegram.clock.now()
    db.add(ExamNotice(source="manual", exam_code="GATE_AG", title="GATE 2027 admit card <out>", url="https://gate.example/a",
                      status="approved", relevant=True, decided_at=now + timedelta(minutes=1)))
    db.add(ExamNotice(source="manual", title="Waiting", url="https://x.example", status="pending"))
    test_id = build_test(bank, title="Full mock 9", kind="full_length")
    publish(bank, test_id)
    from app.models import MockTest
    t = db.get(MockTest, test_id)
    t.release_at = now + timedelta(hours=2)
    db.commit()
    tick.advance(hours=3)
    fake.sent.clear()
    posted = telegram.run(db, SETTINGS, b, state)
    assert any(p.startswith("notice") for p in posted) and any(p.startswith("mock") for p in posted)
    texts = [p["text"] for m, p in fake.sent if m == "sendMessage"]
    assert any("GATE 2027 admit card &lt;out&gt;" in t and "https://gate.example/a" in t for t in texts)
    assert any("Full mock 9" in t for t in texts) and not any("Waiting" in t for t in texts)
    fake.sent.clear()
    assert telegram.run(db, SETTINGS, b, state) == []  # nothing twice


def test_daily_free_test_poster_goes_out_once_a_day(bank, db, tick):
    from datetime import date

    from app import promo
    t = build_test(bank, title="GATE AG full-length mock test 1")
    publish(bank, t)
    sent = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append((request.url.path.rsplit("/", 1)[-1], request.content))
        return httpx.Response(200, json={"ok": True, "result": {}})

    b = telegram.Telegram("123:abc", client=httpx.Client(transport=httpx.MockTransport(handler)))
    on = Settings(telegram_bot_token="123:abc", telegram_chats="@agri_channel", site_url="https://site.example",
                  telegram_promo=True)
    state = {}
    posted = telegram.post_promo(db, on, b, state, slot=0)
    assert len(posted) == 1 and "free test poster" in posted[0] and " GATE_AG " in posted[0]
    photos = [body for m, body in sent if m == "sendPhoto"]
    assert len(photos) == 1 and b"\x89PNG" in photos[0] and b"utm_campaign=promo" in photos[0]
    sent.clear()
    assert telegram.post_promo(db, on, b, state, slot=0) == [] and sent == []  # each slot once
    assert len(telegram.post_promo(db, on, b, state, slot=1)) == 1  # the night post
    assert telegram.run(db, on, b, {"quiz_day": telegram.practice.today().isoformat()}) == []  # not in the 8:00 run
    assert telegram.post_promo(db, SETTINGS, bot()[1], {}, slot=0) == []  # off by default

    # the month only, never the day; once the exam is over, the date goes
    cwc = promo.FEATURED[1]
    assert promo.when(cwc, date(2026, 12, 25)) == "Exam in December 2026"
    assert promo.when(cwc, date(2026, 12, 29)) == "Exam in December 2026"  # the exam day itself
    assert promo.when(cwc, date(2026, 12, 30)) == promo.DONE
    assert promo.when(promo.FEATURED[0], date(2027, 3, 1)) == promo.DONE  # GATE, after February
    over = promo.Post(cwc, promo.pick(db, date(2027, 1, 5)).test, [], date(2027, 1, 5))
    text = promo.caption(over, lambda p, c: p)
    assert "December" not in text and promo.DONE in text
    assert b"PNG" in promo.poster(over, "site.example")[:8]
    post = promo.pick(db, date(2027, 1, 5))
    assert post.exam.code == "GATE_AG" and post.others == []  # only GATE has a free test here


def test_every_caption_fits_telegram(bank, db):
    from datetime import date

    from app import promo
    t = build_test(bank, title="GATE AG full-length mock test 1 " + "with a very long name " * 6)
    publish(bank, t)
    post = promo.pick(db, date(2027, 1, 5))
    for f in promo.FEATURED:
        text = promo.caption(promo.Post(f, post.test, promo.FEATURED, post.day),
                             lambda p, c: "https://agriengg-tests.in" + p + "?utm_source=telegram&utm_campaign=" + c)
        assert promo.visible_length(text) <= 1024 and text.endswith("these exams.")


def test_morning_and_night_posts_feature_different_exams(bank, db):
    from datetime import date

    from app import promo
    for code in ("GATE_AG", "BPSC_AE"):
        t = build_test(bank, title=f"{code} mock", exam_code=code)
        publish(bank, t)
    day = date(2027, 1, 5)
    assert promo.pick(db, day, 0).exam.code != promo.pick(db, day, 1).exam.code
