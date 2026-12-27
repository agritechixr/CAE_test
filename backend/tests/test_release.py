"""Monthly release: tests open only on the 1st at 10:00 IST; scheduled full mocks are spread 2 of each paper per
release, all before the exam when its date is known; a release is announced in one Telegram message."""
from datetime import UTC, date, datetime
from types import SimpleNamespace

from app import release, telegram
from app.core.config import Settings
from app.practice import IST


def at(y, m, d, h=0, mi=0):
    return datetime(y, m, d, h, mi, tzinfo=IST)


def test_next_release_is_the_coming_first_at_ten():
    assert release.next_release(at(2027, 2, 26)) == at(2027, 3, 1, 10)
    assert release.next_release(at(2027, 3, 1, 9, 59)) == at(2027, 3, 1, 10)
    assert release.next_release(at(2027, 3, 1, 10)) == at(2027, 4, 1, 10)  # that one has opened
    assert release.next_release(at(2027, 2, 26), after=2) == at(2027, 5, 1, 10)
    assert release.next_release(at(2027, 11, 5), after=3) == at(2028, 3, 1, 10)


def test_january_2027_has_no_release_as_it_opened_early():
    assert release.next_release(at(2026, 12, 27)) == at(2027, 2, 1, 10)
    assert release.next_release(at(2027, 1, 1, 9)) == at(2027, 2, 1, 10)
    assert release.next_release(at(2026, 12, 27), after=1) == at(2027, 3, 1, 10)


def mock(i, title):
    return SimpleNamespace(id=i, title=title)


def test_plan_gives_two_of_each_paper_per_release_in_order():
    now = at(2027, 12, 26).astimezone(UTC)
    tests = [(mock(10 + n, f"BPSC AE Paper 1 full-length mock test {n}"), "BPSC_AE") for n in (9, 6, 8, 7, 10)]
    tests += [(mock(20 + n, f"BPSC AE Paper 2 full-length mock test {n}"), "BPSC_AE") for n in (6, 7, 8)]
    p = release.plan(tests, now)
    assert [p[10 + n].month for n in (6, 7, 8, 9, 10)] == [1, 1, 2, 2, 3]
    assert [p[20 + n].month for n in (6, 7, 8)] == [1, 1, 2]
    assert all(v.day == 1 and v.hour == 10 for v in p.values())


def test_an_exam_with_a_date_gets_all_its_mocks_before_it(monkeypatch):
    monkeypatch.setattr(release, "exam_dates", lambda: {"GATE_AG": date(2028, 2, 6)})
    now = at(2027, 12, 26).astimezone(UTC)  # releases on 1 Jan and 1 Feb only
    tests = [(mock(n, f"GATE AG full-length mock test {n}"), "GATE_AG") for n in range(6, 13)]
    months = sorted(v.month for v in release.plan(tests, now).values())
    assert months == [1, 1, 1, 1, 2, 2, 2]


def test_a_release_is_announced_in_one_message():
    s = Settings(site_url="https://site.example")
    opened = [(SimpleNamespace(slug=f"t{i}", title=f"T{i}"), e) for i, e in
              enumerate(["GATE AG"] * 4 + ["BPSC AE"] * 4 + ["ICAR PG"] * 2)]
    text = telegram.new_mocks_post(opened, s)
    assert "10 full mock tests" in text and "<b>GATE AG</b>: +4" in text and "<b>ICAR PG</b>: +2" in text
    assert "1st of every month" in text
