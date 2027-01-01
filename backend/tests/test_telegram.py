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
    assert len(posted) == 1 and posted[0].startswith("exams poster ")  # one combined poster, no single-exam one
    photos = [body for m, body in sent if m == "sendPhoto"]
    assert len(photos) == 1 and b"\x89PNG" in photos[0] and b"https://site.example/signup" in photos[0]
    for name in ("GATE AG", "ICAR T-3/T-4", "BPSC AE"):
        assert name.encode() in photos[0]
    sent.clear()
    assert telegram.post_promo(db, on, b, state, slot=0) == [] and sent == []  # each slot once
    assert len(telegram.post_promo(db, on, b, state, slot=1)) == 1  # the night post
    in_run = telegram.run(db, on, b, {"quiz_day": telegram.practice.today().isoformat()})
    assert not [p for p in in_run if "poster" in p]  # not in the 8:00 run
    assert telegram.post_promo(db, SETTINGS, bot()[1], {}, slot=0) == []  # off by default

    # the month only, never the day; once the exam is over, the date goes
    cwc = promo.FEATURED[1]
    assert promo.when(cwc, date(2026, 12, 25)) == "Exam in December 2026"
    assert promo.when(cwc, date(2026, 12, 29)) == "Exam in December 2026"  # the exam day itself
    assert promo.when(cwc, date(2026, 12, 30)) == promo.DONE
    assert promo.when(promo.FEATURED[0], date(2027, 3, 1)) == promo.DONE  # GATE, after February
    bpsc = next(f for f in promo.FEATURED if f.code == "BPSC_AE")
    assert promo.when(bpsc, date(2027, 1, 12)) == "Apply by 12 January 2027"  # the last day itself
    assert promo.when(bpsc, date(2027, 1, 13)).startswith("Applications closed")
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


class Recorder:
    """A fake Telegram that answers like the real one: sendMessage gives a message id; getUpdates gives `updates`."""
    def __init__(self, updates=()):
        self.calls, self.updates, self.next_id = [], list(updates), 100

    def handler(self, request: httpx.Request) -> httpx.Response:
        import json
        method = request.url.path.rsplit("/", 1)[-1]
        body = json.loads(request.content) if request.headers.get("content-type", "").startswith("application/json") else {}
        self.calls.append((method, body))
        if method == "getUpdates":
            out = [u for u in self.updates if u["update_id"] >= body.get("offset", 0)]
            return httpx.Response(200, json={"ok": True, "result": out})
        if method == "sendMessage":
            self.next_id += 1
            return httpx.Response(200, json={"ok": True, "result": {"message_id": self.next_id}})
        return httpx.Response(200, json={"ok": True, "result": True})

    def bot(self):
        return telegram.Telegram("123:abc", client=httpx.Client(transport=httpx.MockTransport(self.handler)))


def member(update_id, chat_id, status, title="AE aspirants"):
    return {"update_id": update_id, "my_chat_member": {"chat": {"id": chat_id, "type": "supergroup", "title": title},
                                                        "new_chat_member": {"status": status}}}


def test_groups_that_add_the_bot_get_the_posts_until_they_remove_it():
    rec = Recorder([member(1, -1001, "member"), member(2, -1002, "administrator", "Other")])
    state = {}
    assert len(telegram.discover_groups(rec.bot(), state)) == 2
    assert telegram.targets(SETTINGS, state) == ["@agri_channel", "-100200", "-1001", "-1002"]
    rec.updates.append(member(3, -1001, "kicked"))
    assert telegram.discover_groups(rec.bot(), state) == ["left group AE aspirants"]
    assert "-1001" not in telegram.targets(SETTINGS, state) and state["update_offset"] == 4


def test_free_list_is_pinned_once_then_edited_in_place(bank, db):
    on = Settings(telegram_bot_token="123:abc", telegram_chats="@agri_channel", site_url="https://site.example",
                  telegram_promo=True)
    rec = Recorder()
    state = {}
    assert telegram.pin_free_list(db, on, rec.bot(), state) == ["pinned list posted in @agri_channel"]
    assert [m for m, _ in rec.calls] == ["sendMessage", "pinChatMessage"]
    assert rec.calls[1][1]["message_id"] == state["pinned"]["@agri_channel"]["id"]
    rec.calls.clear()
    assert telegram.pin_free_list(db, on, rec.bot(), state) == [] and rec.calls == []  # nothing changed
    t = build_test(bank, title="A new free mock")
    publish(bank, t)
    assert telegram.pin_free_list(db, on, rec.bot(), state) == ["pinned list updated in @agri_channel"]
    assert [m for m, _ in rec.calls] == ["editMessageText"] and "A new free mock" in rec.calls[0][1]["text"]


def test_weekly_top_scorers_use_first_names_only():
    assert telegram.first_name("Ravi Kumar Singh") == "Ravi S." and telegram.first_name("Meena") == "Meena"
    text = telegram.toppers_post([("Ravi S.", "GATE AG", "GATE AG mock 1", 72.5)], SETTINGS)
    assert "🥇 <b>Ravi S.</b>: 72.5% in GATE AG mock 1 (GATE AG)" in text


def test_morning_post_is_the_daily_gate_mock_poster_with_a_signup_link(bank, db, tick, monkeypatch):
    from app.mocktests import daily
    monkeypatch.setattr(daily, "EXAM", "GATE_AG")
    t = build_test(bank, title="GATE AG full mock paid", is_free=False)
    publish(bank, t)
    rec = Recorder()
    on = Settings(telegram_bot_token="123:abc", telegram_chats="@agri_channel", site_url="https://site.example",
                  telegram_promo=True)
    posted = telegram.post_promo(db, on, rec.bot(), {}, slot=0)
    assert len(posted) == 1 and "with daily GATE mock" in posted[0]  # the combined poster links today's mock
    photo = [r for r in rec.calls if r[0] == "sendPhoto"]
    assert len(photo) == 1  # one morning post


def test_poster_links_open_signup_then_the_test():
    from app import promo
    assert promo.signup_path("gate-mock-1") == "/signup?next=%2Fstudent%2Ftests%2Fgate-mock-1"


def test_a_group_that_has_not_added_the_bot_does_not_stop_the_others(bank, db, tick):
    t = build_test(bank, title="GATE AG full-length mock test 1")
    publish(bank, t)
    sent = []

    def handler(request: httpx.Request) -> httpx.Response:
        import json
        body = json.loads(request.content) if request.headers.get("content-type", "").startswith("application/json") else {}
        chat = body.get("chat_id") or ("@notyet" if b"@notyet" in request.content else "@agri_channel")
        if chat == "@notyet":
            return httpx.Response(400, json={"ok": False, "description": "Bad Request: chat not found"})
        sent.append(chat)
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 1}})

    b = telegram.Telegram("123:abc", client=httpx.Client(transport=httpx.MockTransport(handler)))
    on = Settings(telegram_bot_token="123:abc", telegram_chats="@agri_channel", telegram_groups="@notyet",
                  site_url="https://site.example", telegram_promo=True)
    assert telegram.targets(on, {}) == ["@agri_channel", "@notyet"]
    posted = telegram.post_promo(db, on, b, {}, slot=1)
    assert any(p.startswith("not sent to @notyet") for p in posted) and any("poster" in p for p in posted)
    assert "@agri_channel" in sent


def test_combined_poster_shows_the_free_places_and_fits_telegram():
    from datetime import date

    from app import promo
    L = lambda p, c: "https://agriengg-tests.in" + p + ("&" if "?" in p else "?") + "utm_source=telegram&utm_campaign=" + c  # noqa: E731
    day = date(2026, 12, 26)
    text = promo.all_exams_caption(L, day, promo.Early(46, 50), "gate-ag-daily-mock-" + "x" * 40)
    assert "first 50 students" in text and "46 of 50" in text and promo.visible_length(text) <= 1024
    assert "month" not in text  # the offer names no length of access
    assert "month" not in promo.instagram_caption("agriengg-tests.in", day, promo.Early(46, 50))
    assert "first 50" not in promo.all_exams_caption(L, day)  # places all taken: no offer line
    assert [f.code for f in promo.poster_exams()] == ["GATE_AG", "ICAR_T3_T4", "BPSC_AE", "UPSSSC_JE_AG", "MPESB_G3_AE",
                                                          "NSC_DT_AE", "OICL_AO_AG"]
    for early in (promo.Early(46, 50), None):
        assert promo.all_exams_poster("site.example", day, early)[:8] == b"\x89PNG\r\n\x1a\n"


def test_each_shared_poster_is_kept_in_a_folder_for_its_day(db, tmp_path):
    on = Settings(telegram_bot_token="123:abc", telegram_chats="@agri_channel", site_url="https://site.example",
                  telegram_promo=True)
    telegram.post_promo(db, on, Recorder().bot(), {}, slot=0, keep=tmp_path)
    day = telegram.clock.now().astimezone(telegram.practice.IST).date().isoformat()
    assert [p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*.png")] == [f"{day}/telegram-poster-morning.png"]
    text = (tmp_path / day / "captions.txt").read_text()
    assert text.startswith("telegram-poster-morning.png\n") and "GATE AG" in text and "<b>" not in text
    assert text.count("#") == 5  # Instagram's limit


def test_day_folders_are_deleted_after_five_days_and_nothing_else(tmp_path):
    from datetime import date
    for name in ("2026-12-25", "2026-12-26", "2026-12-30", "my-own-pics", "abcd-ef-gh"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "a.png").write_text("x")
    (tmp_path / "2026-12-01").write_text("a file, not a folder")
    assert telegram.clear_old(tmp_path, date(2026, 12, 30)) == ["old folder deleted: 2026-12-25"]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["2026-12-01", "2026-12-26", "2026-12-30", "abcd-ef-gh", "my-own-pics"]
    assert telegram.clear_old(tmp_path / "missing", date(2026, 12, 30)) == []


def test_other_approved_links_go_out_in_one_sunday_post(db, tick):
    from datetime import date
    from app.core import clock
    now = clock.now()

    def add(title, source="opsc", exam=None, until=None, status="approved"):
        db.add(ExamNotice(source=source, exam_code=exam, title=title, url=f"https://example.gov.in/{len(title)}?a=1&b=2",
                          status=status, relevant=True, found_at=now, decided_at=now, show_until=until))
    add("Odisha: OPSC: Assistant Agriculture Engineer")
    add("CSSRI Karnal: Walk-in-interview for <one> Young Professional-II", "cssri")
    add("BPSC notice about our own exam", "bpsc", "BPSC_AE")
    add("IISS Bhopal: an interview that is over", "iiss", until=date(2020, 1, 1))
    add("IARI New Delhi: waiting for approval", "iari", status="pending")
    db.commit()
    fake, b = bot()
    sunday, state = date(2027, 1, 3), {}
    post = lambda day: telegram.post_week_links(db, SETTINGS, b, state, now + timedelta(minutes=1), day)  # noqa: E731
    assert post(sunday - timedelta(days=2)) == [] and fake.sent == []  # started on a Friday: waits
    assert post(sunday) == ["weekly links (2)"]
    assert [p["chat_id"] for _, p in fake.sent] == ["@agri_channel", "-100200"]
    text = fake.sent[0][1]["text"]
    assert "Assistant Agriculture Engineer</a>" in text and "&lt;one&gt;" in text and "?a=1&amp;b=2" in text
    assert "our own exam" not in text and "is over" not in text and "waiting" not in text
    assert text.index("government posts") < text.index("Project jobs")
    fake.sent.clear()
    assert post(sunday) == [] and post(sunday + timedelta(days=3)) == [] and fake.sent == []  # once a week
    assert post(sunday + timedelta(days=8)) == [] and fake.sent == []  # Monday after a missed Sunday: nothing new to send
    # Only the exam on our site is posted by itself, the next morning.
    assert [n.source for n in telegram.new_notices(db, now - timedelta(days=1))] == ["bpsc"]


def test_a_full_week_of_links_fits_one_telegram_message():
    import re
    from html import unescape
    rows = [ExamNotice(source="cssri" if i % 2 else "opsc", title="T" * 60 + " word" * 80, url="https://x.gov.in/" + "u" * 200)
            for i in range(45)]
    text = telegram.week_links_post(rows, SETTINGS)
    assert text.count("<a href") == telegram.WEEKLY_LINKS and "25 more" in text
    assert len(unescape(re.sub(r"<[^>]+>", "", text))) <= 4096


def test_admin_shares_one_notice_and_it_is_not_posted_again(admin, db):
    from datetime import date

    from app.api.v1.notices import telegram_bot
    from app.core import clock
    from app.core.config import get_settings
    from app.main import app
    now = clock.now()
    rows = [ExamNotice(source=s, exam_code=e, title=f"Notice <{s}>", url=f"https://example.gov.in/{s}", status=st,
                       relevant=True, found_at=now, decided_at=None if st == "pending" else now)
            for s, e, st in (("bpsc", "BPSC_AE", "pending"), ("cssri", None, "approved"), ("opsc", None, "hidden"))]
    db.add_all(rows)
    db.commit()
    exam, job, hidden = (r.id for r in rows)
    share = lambda i: admin["client"].post(f"/api/v1/admin/notices/{i}/telegram")  # noqa: E731

    assert admin["client"].get("/api/v1/admin/notices").json()["telegram"] is False  # not set up: no button
    assert share(exam).status_code == 503

    fake, b = bot()
    app.dependency_overrides[telegram_bot] = lambda: b
    app.dependency_overrides[get_settings] = lambda: SETTINGS
    assert admin["client"].get("/api/v1/admin/notices").json()["telegram"] is True
    r = share(exam)
    assert r.status_code == 200, r.text
    assert (r.json()["sent"], r.json()["chats"]) == (2, 2)
    assert r.json()["notice"]["status"] == "approved" and r.json()["notice"]["telegram_at"]  # approved too
    assert [p["chat_id"] for _, p in fake.sent] == ["@agri_channel", "-100200"]
    assert "Exam notice" in fake.sent[0][1]["text"] and "Notice &lt;bpsc&gt;" in fake.sent[0][1]["text"]
    assert share(exam).status_code == 409 and share(hidden).status_code == 409 and len(fake.sent) == 2
    assert share(job).status_code == 200 and "Project job" in fake.sent[-1][1]["text"]

    # Neither the next morning's post nor the Sunday list sends them again.
    fake.sent.clear()
    state = {"quiz_day": telegram.practice.today().isoformat(), "last_run": (now - timedelta(days=1)).isoformat(),
             "links_week": "2099-01-01"}
    assert not [p for p in telegram.run(db, SETTINGS, b, state) if p.startswith("notice")]
    assert telegram.post_week_links(db, SETTINGS, b, {}, now + timedelta(minutes=1), date(2027, 1, 3)) == []
    assert fake.sent == []


def test_a_notice_telegram_refuses_stays_waiting_and_can_be_shared_again(admin, db):
    from app.api.v1.notices import telegram_bot
    from app.core.config import get_settings
    from app.main import app
    n = ExamNotice(source="opsc", title="Assistant Agriculture Engineer", url="https://x.example/1", status="pending")
    db.add(n)
    db.commit()
    refuse = httpx.MockTransport(lambda _: httpx.Response(403, json={"ok": False, "description": "bot was kicked"}))
    app.dependency_overrides[telegram_bot] = lambda: telegram.Telegram("1:a", client=httpx.Client(transport=refuse))
    app.dependency_overrides[get_settings] = lambda: SETTINGS
    assert admin["client"].post(f"/api/v1/admin/notices/{n.id}/telegram").status_code == 502
    db.refresh(n)
    assert n.status == "pending" and telegram.read_shared() == {}


def test_every_post_ends_with_our_telegram_whatsapp_and_website_links(db):
    import re
    from datetime import date
    from html import unescape

    from app import promo
    s = Settings(telegram_bot_token="1:a", telegram_chats="@agriengg_test,@other", site_url="https://agriengg-tests.in",
                 whatsapp_channel="https://whatsapp.com/channel/0029Vb0000000000000000000",
                 instagram_page="https://www.instagram.com/agrienggtest/", linkedin_page="https://www.linkedin.com/company/123456789")
    end = telegram.footer(s)
    assert "https://t.me/agriengg_test" in end and s.whatsapp_channel in end and s.linkedin_page in end and s.instagram_page in end and "agriengg-tests.in/signup\n" in end and "agriengg-tests.in/mock-tests" in end
    assert "@other" not in end and "WhatsApp" not in telegram.footer(SETTINGS) and "LinkedIn" not in telegram.footer(SETTINGS)  # not set: left out
    n = ExamNotice(id=1, source="opsc", title="A notice", url="https://x.example")
    for text in (telegram.notice_post(n, s), telegram.week_links_post([n], s), telegram.free_list(db, s),
                 telegram.toppers_post([("Ravi K.", "GATE AG", "Mock 1", 80.0)], s), telegram.new_mocks_post([], s)):
        assert text.endswith(end)
    poster = promo.all_exams_caption(lambda p, c: telegram.link(s, p, c), date(2026, 12, 30)) + telegram.footer(s, signup=False)
    assert poster.count("https://agriengg-tests.in/signup\n") == 1 and s.instagram_page in poster
    # The poster text must stay inside Telegram's 1,024 characters under a picture on every coming day.
    for n in range(120):
        for early in (promo.Early(29, 50), None):
            caption = promo.all_exams_caption(lambda p, c: telegram.link(s, p, c), date(2026, 12, 30) + timedelta(days=n),
                                              early, "x" * 45) + telegram.footer(s, signup=False)
            assert len(unescape(re.sub(r"<[^>]+>", "", caption)).encode("utf-16-le")) // 2 <= 1010


def test_poster_colours_change_each_day_and_the_pattern_each_post():
    from app import promo
    from datetime import date, timedelta
    day = date(2027, 1, 1)
    themes = [promo.design(day + timedelta(days=k))[0].name for k in range(7)]
    assert len(set(themes)) == 7  # a week without a repeat
    for k in range(7):
        d = day + timedelta(days=k)
        assert promo.design(d, 0)[0] == promo.design(d, 1)[0]  # same colours all day
        assert promo.design(d, 0)[1] != promo.design(d, 1)[1]  # morning and evening look different
