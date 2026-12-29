"""Monthly prediction: the month split at the person's own dasha dates, plus an overall reading."""
import json
from datetime import date, datetime, time, timedelta, timezone

import pytest

from jyotish.adapter import Adapter
from jyotish.engine import chart as charts
from jyotish.engine import monthly, synthesis
from jyotish.engine.service import Service
from jyotish.engine.store import Store

ME = "telegram-111"
RAVI = {"name": "Ravi Kumar", "birth_date": "1990-05-15", "birth_time": "10:30", "birth_place": "Vijayawada, India"}


@pytest.fixture
def service(tmp_path):
    s = Service(Store(tmp_path), now=lambda: datetime(2026, 12, 10, 9, tzinfo=timezone.utc))
    s.create_profile(ME, RAVI)
    return s


@pytest.fixture
def person(delhi):
    return charts.calculate(date(1990, 5, 15), time(10, 30), delhi)


def test_this_month_is_read_around_today(service):
    r = service.monthly(ME, {"name": "Ravi", "month": "this"})
    assert (r["month"], r["overall_for"], r["days_left"]) == ("2026-12", "2026-12-10", 21)
    assert sum(p["now"] for p in r["periods"]) == 1


def test_other_months_are_read_around_the_middle(service):
    for text in ("2027-01", "next"):
        r = service.monthly(ME, {"name": "Ravi", "month": text})
        assert (r["month"], r["overall_for"]) == ("2027-01", "2027-01-15")
        assert "days_left" not in r and not any(p["now"] for p in r["periods"])


@pytest.mark.parametrize("text", ["2026-13", "December", "2026", "1980-01", "2199-01"])
def test_bad_or_impossible_months_are_refused(service, text):
    with pytest.raises(ValueError):
        service.monthly(ME, {"name": "Ravi", "month": text})


def test_periods_cover_the_month_and_match_the_running_dasha(person):
    for n in range(36):
        first = date(2025 + n // 12, n % 12 + 1, 1)
        start = datetime(first.year, first.month, 1, tzinfo=timezone.utc)
        end = (start + timedelta(days=32)).replace(day=1)
        rows = monthly.windows(person, start, end)
        assert 1 <= len(rows) <= monthly.MOST and rows[0]["start"] == start and rows[-1]["end"] == end
        assert all(a["end"] == b["start"] for a, b in zip(rows, rows[1:]))
        for row in rows:
            running = charts.running_dasha(person, row["start"] + (row["end"] - row["start"]) / 2)
            assert row["lords"][:3] == [running[k]["lord"] for k in ("mahadasha", "antardasha", "pratyantardasha")]


def test_each_period_says_how_its_lord_does_and_what_it_touches(service):
    for p in service.monthly(ME, {"name": "Ravi", "month": "this"})["periods"]:
        assert p["tone"] in ("favourable", "difficult", "mixed") and p["why"]
        assert p["start"] <= p["end"] and set(p["touches"]) <= set(synthesis.TOPICS)


def test_overall_has_the_topic_and_the_main_areas(service):
    r = service.monthly(ME, {"name": "Ravi", "month": "this"})
    assert r["overall"]["topic"] == "general" and set(r["areas"]) == {"career", "money", "marriage", "wellbeing"}
    assert all("lean" in a and "firmness" in a for a in r["areas"].values())
    r = service.monthly(ME, {"name": "Ravi", "topic": "career", "month": "this"})
    assert r["overall"]["topic"] == "career" and "areas" not in r


def test_overall_equals_the_reading_for_that_day(service):
    month = service.monthly(ME, {"name": "Ravi", "topic": "career", "month": "2027-03"})
    day = service.reading(ME, {"name": "Ravi", "topic": "career", "date": "2027-03-15"})
    assert month["overall"]["consolidated"]["lean"] == day["combined"]["consolidated"]["lean"]
    assert month["overall"]["parashari"] == day["combined"]["parashari"]


def test_known_sun_ingress_and_sorted_transits(service):
    moves = service.monthly(ME, {"name": "Ravi", "month": "2027-01"})["sign_changes"]
    assert any(m["planet"] == "Sun" and "Capricorn" in m["to"] and m["date"] in ("2027-01-14", "2027-01-15") for m in moves)
    assert [m["date"] for m in moves] == sorted(m["date"] for m in moves)
    assert all(m["date"].startswith("2027-01") for m in moves)


def test_moon_in_the_eighth_comes_once_or_twice_for_about_two_days(service):
    for month in ("2026-12", "2027-01", "2027-02"):
        spans = service.monthly(ME, {"name": "Ravi", "month": month})["chandrashtama"]
        assert 1 <= len(spans) <= 2
        assert all((date.fromisoformat(s["end"][:10]) - date.fromisoformat(s["start"][:10])).days <= 3 for s in spans)


def test_date_margin_for_a_birth_time_off_by_a_minute(person, delhi):
    later = charts.calculate(date(1990, 5, 15), time(10, 31), delhi)
    at = datetime(2027, 1, 1, tzinfo=timezone.utc)
    ends = [date.fromisoformat(charts.running_dasha(c, at)["mahadasha"]["end"]) for c in (person, later)]
    assert abs(abs((ends[1] - ends[0]).days) - monthly.margin_days(person)) <= 1


def test_unknown_birth_time_gives_transits_but_no_dasha_dates(service):
    service.create_profile(ME, {"name": "Sita", "birth_date": "1992-02-02", "birth_time_unknown": True,
                                "birth_place": "Vijayawada, India"})
    r = service.monthly(ME, {"name": "Sita"})
    assert r["periods"] == [] and r["sign_changes"] and "birth time" in r["note"]
    assert "Sita" in service.monthly_text(ME, "Sita", None)


def test_command_and_tool(service):
    a = Adapter(service, lambda: None, {"HERMES_SESSION_PLATFORM": "telegram", "HERMES_SESSION_ACTOR_ID": "111"}.get)
    assert json.loads(a.handler("monthly")({"name": "Ravi"}, session_id="s"))["from"] == "2026-11-10"
    run = lambda text: a.command(a.month_command)(text, platform="telegram", source=type("S", (), {"user_id": "111"})())
    assert "10 Nov 2026 to 10 Jan 2027" in run("Ravi") and "December 2026" in run("Ravi this") and "January 2027" in run("Ravi 2027-01") and "January 2027" in run("Ravi next")
    assert "Usage" in run("")
