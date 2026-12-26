from datetime import date, datetime, time, timezone

import pytest

from jyotish.engine import chart, constants as C, matching, muhurta, panchang, transits
from jyotish.engine.places import Place


@pytest.fixture
def gandhi():
    """M. K. Gandhi, 07:12 local mean time (UTC+4:38:31), Porbandar: Libra lagna, Moon in Cancer, Sun in Virgo."""
    return chart.calculate(date(1869, 10, 2), time(7, 33, 29),
                           Place("Porbandar", 21.6417, 69.6293, "Etc/GMT-5"))


@pytest.fixture
def person(delhi):
    return chart.calculate(date(1990, 5, 15), time(10, 30), delhi)


def test_positions_match_published_values_for_24_dec_2026(delhi):
    # Drik Panchang, New Delhi, 08:11: Moon 68.78, Mars 134.39.
    c = chart.calculate(date(2026, 12, 24), time(8, 11), delhi)
    assert c["planets"]["Moon"]["longitude"] == pytest.approx(68.78, abs=0.05)
    assert c["planets"]["Mars"]["longitude"] == pytest.approx(134.39, abs=0.05)


def test_well_known_chart(gandhi):
    assert gandhi["lagna"]["sign"].startswith("Tula")
    assert gandhi["planets"]["Moon"]["sign"].startswith("Karka")
    assert gandhi["planets"]["Sun"]["sign"].startswith("Kanya")
    assert {gandhi["planets"][p]["sign"][:4] for p in ("Mars", "Mercury", "Venus")} == {"Tula"}


def test_houses_cover_every_planet_once(person):
    assert sorted(p for h in person["houses"] for p in h["planets"]) == sorted(C.PLANETS)
    assert person["houses"][0]["sign"] == person["lagna"]["sign"]


def test_rahu_and_ketu_are_opposite(person):
    rahu, ketu = (person["planets"][p]["longitude"] for p in ("Rahu", "Ketu"))
    assert (ketu - rahu) % 360 == pytest.approx(180, abs=1e-3)


@pytest.mark.parametrize("lon, d9, d10", [(0, 0, 0), (29.9, 8, 9), (30, 9, 9), (60, 6, 2), (95, 4, 0)])
def test_divisional_charts(lon, d9, d10):
    assert chart.navamsa(lon) == d9
    assert chart.dasamsa(lon) == d10


def test_dasha_starts_from_the_birth_nakshatra_and_spans_120_years():
    born = datetime(2000, 1, 1, tzinfo=timezone.utc)
    periods = chart.dashas(3.5 * 360 / 27, born)  # half way through Rohini: Moon, 5 of 10 years left
    assert periods[0]["lord"] == "Moon"
    assert (periods[0]["end"] - born).days == pytest.approx(5 * 365.25, abs=1)
    assert [p["lord"] for p in periods[1:4]] == ["Mars", "Rahu", "Jupiter"]
    parts = chart.divide(periods[1])
    assert parts[0]["lord"] == "Mars" and abs(parts[-1]["end"] - periods[1]["end"]).total_seconds() < 1


def test_running_dasha_levels_nest(person):
    d = chart.running_dasha(person, datetime(2026, 12, 24, tzinfo=timezone.utc))
    assert d["mahadasha"]["start"] <= d["antardasha"]["start"] <= d["pratyantardasha"]["start"] <= "2026-12-24"
    assert "2026-12-24" <= d["pratyantardasha"]["end"] <= d["antardasha"]["end"] <= d["mahadasha"]["end"]


def test_ashtakavarga_totals_are_the_classical_ones(person):
    table = person["ashtakavarga"]
    assert {p: sum(table[p]) for p in C.SEVEN} == {"Sun": 48, "Moon": 49, "Mars": 39, "Mercury": 54, "Jupiter": 56,
                                                   "Venus": 52, "Saturn": 39}
    assert sum(table["Sarva"]) == 337


def test_unknown_birth_time_withholds_time_dependent_parts(delhi):
    c = chart.calculate(date(1990, 5, 15), None, delhi)
    assert not {"lagna", "houses", "mahadashas", "ashtakavarga"} & set(c)
    assert "unknown" in c["warnings"][0]
    assert chart.running_dasha(c, datetime.now(timezone.utc)) is None
    assert "Lagna" not in chart.as_text("X", c).split("Note:")[0]


def test_dst_gap_and_overlap_are_refused_until_resolved():
    with pytest.raises(chart.BirthTimeError, match="did not exist"):
        chart.birth_moment(date(2020, 3, 8), time(2, 30), "America/New_York")
    with pytest.raises(chart.BirthTimeError, match="twice"):
        chart.birth_moment(date(2020, 11, 1), time(1, 30), "America/New_York")
    first = chart.birth_moment(date(2020, 11, 1), time(1, 30), "America/New_York", fold=0)
    second = chart.birth_moment(date(2020, 11, 1), time(1, 30), "America/New_York", fold=1)
    assert (second.astimezone(timezone.utc) - first.astimezone(timezone.utc)).seconds == 3600


def test_wartime_india_offset_is_applied():
    assert chart.birth_moment(date(1943, 6, 1), time(6), "Asia/Kolkata").strftime("%z") == "+0630"


# --- transits -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("current, number, good", [(5, 1, True), (7, 3, False), (6, 2, True), (4, 9, True), (14, 1, True)])
def test_tara(current, number, good):
    t = transits.tara(5, current)
    assert (t["number"], t["favourable"]) == (number, good)


def test_sade_sati_phases():
    assert "first" in transits.sade_sati(11, 0) and "peak" in transits.sade_sati(0, 0)
    assert "last" in transits.sade_sati(1, 0) and "Ashtama" in transits.sade_sati(7, 0)
    assert transits.sade_sati(5, 0) == "none"


def test_daily_uses_the_day_asked_about(person, delhi):
    d = transits.daily(person, date(2026, 12, 24), delhi)
    assert d["transits"]["Mars"]["sign"].startswith("Simha")
    assert d["transits"]["Moon"]["nakshatra"] == "Ardra"
    assert d["dasha"]["mahadasha"] and d["panchang"]["date"] == "2026-12-24"
    other = transits.daily(person, date(2027, 1, 24), delhi)
    assert other["transits"]["Moon"]["sign"] != d["transits"]["Moon"]["sign"]


# --- matching -------------------------------------------------------------------------------------------------

def moon_chart(nak, pada=1):
    lon = nak * 360 / 27 + (pada - 0.5) * 360 / 108
    return {"time_known": True, "warnings": [], "mangal_dosha": {"present": False}, "planets": {"Moon": {
        "longitude": lon, "sign_index": int(lon // 30), "nakshatra_index": nak, "nakshatra": C.NAKSHATRAS[nak], "pada": pada}}}


def test_koota_maxima_and_total():
    r = matching.match(moon_chart(0), moon_chart(1))
    assert [k["out_of"] for k in r["kootas"].values()] == [1, 2, 3, 4, 5, 6, 7, 8]
    assert r["total"] == sum(k["points"] for k in r["kootas"].values())


def test_same_nakshatra_has_nadi_and_rajju_dosha():
    r = matching.match(moon_chart(3, 1), moon_chart(3, 1))
    assert r["kootas"]["Nadi"]["points"] == 0 and r["rajju"]["dosha"]
    assert r["total"] == 28


def test_shashtashtaka_loses_bhakoot():
    r = matching.match(moon_chart(0), moon_chart(12, 2))  # Aries, Virgo: 6/8
    assert r["kootas"]["Bhakoot"]["points"] == 0


def test_every_pair_scores_within_range():
    for g in range(27):
        for b in range(27):
            r = matching.match(moon_chart(g), moon_chart(b))
            assert 0 <= r["total"] <= 36
            assert all(0 <= k["points"] <= k["out_of"] for k in r["kootas"].values())


# --- muhurta --------------------------------------------------------------------------------------------------

def overlap(day, jd_start, jd_end):
    return [s.name for s in day.inauspicious() if s.start < jd_end - 1e-9 and s.end > jd_start + 1e-9]


def test_windows_never_touch_a_bad_kala_and_obey_the_rule(delhi, person):
    from datetime import timedelta
    seen = 0
    for name, rule in muhurta.ACTIVITIES.items():
        for n in range(0, 60, 3):
            day = panchang.day(date(2027, 2, 1) + timedelta(days=n), delhi)
            for w in muhurta.windows_for_day(rule, day, {"P": person}):
                seen += 1
                assert not overlap(day, w["start"], w["end"]), name
                assert w["limbs"]["nakshatra"] in rule.nakshatras
                assert w["limbs"]["tithi"] % 15 + 1 not in (4, 9, 14, 15)
    assert seen > 50


def test_marriage_is_blocked_in_kharmas(delhi):
    r = muhurta.search("marriage", date(2026, 12, 20), 10, delhi)
    assert r["windows"] == [] and any("Kharmas" in k for k in r["days_ruled_out"])


def test_search_sorts_by_score_and_skips_the_past(delhi):
    from zoneinfo import ZoneInfo
    now = datetime(2027, 2, 10, 12, tzinfo=ZoneInfo("Asia/Kolkata"))
    r = muhurta.search("business_start", date(2027, 2, 10), 45, delhi, after=now)
    scores = [w["score"] for w in r["windows"]]
    assert scores and scores == sorted(scores, reverse=True)
    assert all((w["date"], w["start"]) >= ("2027-02-10", "12:00") for w in r["windows"])


def test_unknown_activity_and_range_are_refused(delhi):
    with pytest.raises(ValueError, match="Choose from"):
        muhurta.search("surgery", date(2027, 1, 1), 5, delhi)
    with pytest.raises(ValueError, match="120"):
        muhurta.search("travel", date(2027, 1, 1), 500, delhi)
