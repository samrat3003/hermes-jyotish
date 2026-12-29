"""The default monthly view: one month either side of today, cut at dasha dates."""
from datetime import date, datetime, timedelta, timezone

import pytest

from jyotish.engine import monthly, synthesis
from jyotish.engine.service import Service
from jyotish.engine.store import Store

ME = "telegram-111"
RAVI = {"name": "Ravi Kumar", "birth_date": "1990-05-15", "birth_time": "10:30", "birth_place": "Vijayawada, India"}


def at(tmp_path, *when, **extra):
    s = Service(Store(tmp_path), now=lambda: datetime(*when, 9, tzinfo=timezone.utc))
    s.create_profile(ME, RAVI | extra)
    return s


def test_29_december_looks_from_29_november_to_29_january(tmp_path):
    r = at(tmp_path, 2026, 12, 29).monthly(ME, {"name": "Ravi"})
    assert (r["from"], r["today"], r["to"]) == ("2026-11-29", "2026-12-29", "2027-01-29")
    assert [(p["start"], p["end"], p["lord"], p["when"]) for p in r["periods"]] == [
        ("2026-11-29", "2026-12-01", "Jupiter", "past"), ("2026-12-01", "2027-01-22", "Saturn", "now"),
        ("2027-01-22", "2027-01-29", "Mercury", "coming")]


@pytest.mark.parametrize("today, first, last", [
    (date(2027, 3, 31), date(2027, 2, 28), date(2027, 4, 30)), (date(2027, 1, 30), date(2026, 12, 30), date(2027, 2, 28)),
    (date(2028, 1, 31), date(2027, 12, 31), date(2028, 2, 29))])
def test_short_months_use_their_last_day(today, first, last):
    assert (monthly.shift(today, -1), monthly.shift(today, 1)) == (first, last)


def test_periods_join_up_and_one_is_now(tmp_path):
    s = at(tmp_path, 2026, 12, 29)
    for n in range(0, 4000, 97):
        moment = datetime(2020, 1, 5, 9, tzinfo=timezone.utc) + timedelta(days=n)
        s.now = lambda: moment
        r = s.monthly(ME, {"name": "Ravi"})
        rows = r["periods"]
        assert rows[0]["start"] == r["from"] and rows[-1]["end"] == r["to"]
        assert all(a["end"] == b["start"] for a, b in zip(rows, rows[1:]))
        assert [p["when"] for p in rows].count("now") == 1
        for p in rows:
            parts = p.get("parts", [])
            assert len(parts) <= 10
            assert not parts or (parts[0]["start"], parts[-1]["end"]) == (p["start"], p["end"])


def test_long_periods_are_split_further_and_short_ones_are_not(tmp_path):
    first, long, last = at(tmp_path, 2026, 12, 29).monthly(ME, {"name": "Ravi"})["periods"]
    assert "parts" not in first and "parts" not in last and len(long["parts"]) > 3
    assert [p["when"] for p in long["parts"]].count("now") == 1
    assert (last["runs_from"], last["runs_to"] > "2027-01-29") == ("2027-01-22", True)


def test_transits_belong_to_the_period_they_fall_in(tmp_path):
    r = at(tmp_path, 2026, 12, 29).monthly(ME, {"name": "Ravi"})
    moves = [(m["planet"], m["date"]) for p in r["periods"] for m in p["sign_changes"]]
    assert ("Sun", "2026-12-16") in moves and len(moves) == len(set(moves))
    for p in r["periods"]:
        assert all(p["start"] <= m["date"] <= p["end"] for m in p["sign_changes"])
        assert set(p["touches"]) <= set(synthesis.TOPICS)
    assert sum(len(p["quiet_days"]) for p in r["periods"]) >= 2


def test_background_is_kept_small_and_named_months_still_work(tmp_path):
    s = at(tmp_path, 2026, 12, 29)
    r = s.monthly(ME, {"name": "Ravi", "topic": "career"})
    assert set(r["background"]) == {"career"} and "overall" not in r and "transits" not in r
    assert all(set(p["touches"]) <= {"career"} for p in r["periods"])
    assert s.monthly(ME, {"name": "Ravi", "month": "this"})["month"] == "2026-12"


def test_newborn_window_starts_at_birth_and_unknown_time_still_answers(tmp_path):
    s = at(tmp_path, 2026, 12, 29)
    s.create_profile(ME, RAVI | {"name": "Baby", "birth_date": "2026-12-20"})
    assert s.monthly(ME, {"name": "Baby"})["from"] == "2026-12-20"
    s.create_profile(ME, {"name": "Sita", "birth_date": "1992-02-02", "birth_time_unknown": True,
                          "birth_place": "Vijayawada, India"})
    r = s.monthly(ME, {"name": "Sita"})
    assert r["periods"] == [] and r["sign_changes"] and "birth time" in r["note"]


def test_text_lists_the_window(tmp_path):
    text = at(tmp_path, 2026, 12, 29).monthly_text(ME, "Ravi", None)
    assert "29 Nov 2026 to 29 Jan 2027" in text and "01 Dec to 22 Jan" in text and "(now)" in text
