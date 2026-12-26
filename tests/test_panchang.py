"""Expected values are the published Drik Panchang timings for New Delhi, 24 December 2026."""
from datetime import date

import pytest

from jyotish.engine import ephemeris as eph
from jyotish.engine import panchang
from jyotish.engine.places import Place

ON = date(2026, 12, 24)


def minutes(text):
    hours, mins = text.split()[0].split(":")
    return int(hours) * 60 + int(mins)


@pytest.fixture
def summary(delhi):
    return panchang.day(ON, delhi).summary()


def spans(summary, name):
    return [(s["start"], s["end"]) for g in ("auspicious", "inauspicious") for s in summary[g] if s["name"] == name]


@pytest.mark.parametrize("name, expected", [
    ("Rahu Kalam", [("13:38", "14:56")]), ("Yamagandam", [("07:11", "08:28")]),
    ("Gulika Kalam", [("09:46", "11:03")]), ("Dur Muhurtam", [("10:37", "11:19"), ("14:45", "15:26")]),
    ("Abhijit Muhurta", [("12:00", "12:41")]), ("Varjyam", [("12:12", "13:35")]),
    ("Amrita Kala", [("17:04", "18:28")])])
def test_kalas_match_published_times(summary, name, expected):
    actual = spans(summary, name)
    assert len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert [minutes(t) for t in got] == pytest.approx([minutes(t) for t in want], abs=2)


def test_limbs_match_published_values(summary):
    assert minutes(summary["sunrise"]) == pytest.approx(7 * 60 + 11, abs=1)
    assert minutes(summary["sunset"]) == pytest.approx(17 * 60 + 30, abs=1)
    assert summary["weekday"] == "Thursday"
    assert summary["lunar_month_amanta"] == "Margashirsha"
    assert summary["tithi"][0]["name"] == "Krishna Pratipada"
    assert minutes(summary["tithi"][0]["until"]) == pytest.approx(3 * 60 + 7, abs=2)
    assert summary["nakshatra"][0]["name"] == "Ardra"
    assert minutes(summary["nakshatra"][0]["until"]) == pytest.approx(60 + 46, abs=2)
    assert summary["yoga"][0]["name"] == "Shukla"
    assert summary["karana"][0]["name"] == "Balava"


def test_choghadiya_and_hora_follow_the_weekday(summary):
    assert [c["name"] for c in summary["choghadiya"][:2]] == ["Shubh", "Rog"]
    amrit = [c for c in summary["choghadiya"] if c["name"] == "Amrit"][0]
    assert minutes(amrit["start"]) == pytest.approx(13 * 60 + 38, abs=2)
    assert summary["hora"][0]["name"] == "Jupiter"
    assert len(summary["hora"]) == 24


def test_adhika_month_is_detected(delhi):
    # 2026 has an Adhika Jyeshtha, 17 May to 15 June.
    assert panchang.day(date(2026, 6, 1), delhi).summary()["lunar_month_amanta"] == "Adhika Jyeshtha"
    assert panchang.day(date(2026, 6, 20), delhi).summary()["lunar_month_amanta"] == "Jyeshtha"


def test_every_kala_lies_within_its_day_all_year(delhi):
    for month in range(1, 13):
        d = panchang.day(date(2027, month, 15), delhi)
        for span in d.inauspicious():
            assert span.start < span.end and span.end > d.sunrise and span.start < d.next_sunrise
        assert [s for s in d.inauspicious() if s.name == "Rahu Kalam"]


def test_polar_night_is_reported_not_invented():
    with pytest.raises(ValueError, match="does not rise"):
        panchang.day(ON, Place("Tromso", 69.65, 18.96, "Europe/Oslo"))


def test_lahiri_ayanamsa_at_j2000():
    assert eph.ayanamsa(2451545.0) == pytest.approx(23.853, abs=0.01)
