from datetime import date, datetime, time, timezone

import pytest

from jyotish.engine import chart as charts
from jyotish.engine import constants as C
from jyotish.engine import jaimini, synthesis, transits

ARIES, TAURUS, GEMINI, CANCER, LEO, VIRGO, LIBRA, SCORPIO, SAGITTARIUS, CAPRICORN, AQUARIUS, PISCES = range(12)


def placed(lagna, degree=10, **signs):
    return {"lagna": {"sign_index": lagna}, "birth": {"utc": "2000-01-01T00:00:00+00:00"}, "time_known": True,
            "planets": {p: {"sign_index": s, "longitude": s * 30 + degree} for p, s in signs.items()}}


@pytest.fixture
def example():
    """Published worked example: supastro.com/guides/jaimini-chara-dasha-step-by-step."""
    return placed(ARIES, Sun=LEO, Mercury=LEO, Venus=LEO, Moon=TAURUS, Rahu=TAURUS, Mars=CANCER, Jupiter=GEMINI,
                  Saturn=LIBRA, Ketu=SCORPIO)


@pytest.fixture
def person(delhi):
    return charts.calculate(date(1990, 5, 15), time(10, 30), delhi)


def test_chara_dasha_matches_the_published_example(example):
    periods = jaimini.chara_dashas(example, cycles=1)
    assert [p["sign"] for p in periods] == list(range(12))
    assert [jaimini.dasha_years(s, example["planets"]) for s in range(12)] == [3, 3, 2, 2, 12, 1, 10, 8, 6, 3, 9, 9]
    assert (periods[-1]["end"] - periods[0]["start"]).days == 68 * 365.25


def test_antardashas_start_after_the_dasha_sign_and_end_with_it(example):
    first = jaimini.chara_dashas(example)[0]
    parts = jaimini.antardashas(first, 1)
    assert [p["sign"] for p in parts] == [*range(1, 12), 0]
    assert parts[0]["start"] == first["start"] and abs((parts[-1]["end"] - first["end"]).total_seconds()) < 1
    assert jaimini.antardashas(first, -1)[0]["sign"] == PISCES


@pytest.mark.parametrize("lagna, step", [(ARIES, 1), (LEO, 1), (VIRGO, 1), (LIBRA, 1), (AQUARIUS, 1), (PISCES, 1),
                                         (TAURUS, -1), (GEMINI, -1), (CANCER, -1), (SCORPIO, -1), (SAGITTARIUS, -1),
                                         (CAPRICORN, -1)])
def test_direction_comes_from_the_ninth_house(lagna, step):
    assert jaimini.dasha_step(lagna) == step


def test_co_lord_rules(example):
    planets = example["planets"]
    planets["Mars"]["sign_index"] = SCORPIO  # both co-lords in the sign
    assert jaimini.dasha_years(SCORPIO, planets) == 12
    planets["Moon"]["sign_index"] = CANCER  # Saturn and Rahu now each stand alone: the higher degree decides
    planets["Rahu"]["longitude"] = 30 + 25
    assert jaimini.dasha_years(AQUARIUS, planets) == 9
    planets["Saturn"]["longitude"] = 180 + 28
    assert jaimini.dasha_years(AQUARIUS, planets) == 4


def test_karakas_rank_by_degree_in_sign(person):
    who = jaimini.karakas(person)
    degrees = [person["planets"][p]["longitude"] % 30 for p in who.values()]
    assert list(who) == ["AK", "AmK", "BK", "MK", "PK", "GK", "DK"]
    assert degrees == sorted(degrees, reverse=True) and set(who.values()) == set(C.SEVEN)


def test_rashi_drishti():
    assert jaimini.aspected_signs(ARIES) == {LEO, SCORPIO, AQUARIUS}
    assert jaimini.aspected_signs(TAURUS) == {CANCER, LIBRA, CAPRICORN}
    assert jaimini.aspected_signs(GEMINI) == {VIRGO, SAGITTARIUS, PISCES}
    assert all((a in jaimini.aspected_signs(b)) == (b in jaimini.aspected_signs(a)) for a in range(12) for b in range(12))


@pytest.mark.parametrize("sign, lord, pada", [(ARIES, GEMINI, LEO), (ARIES, ARIES, CAPRICORN), (ARIES, LIBRA, CAPRICORN),
                                              (ARIES, CANCER, CANCER), (ARIES, CAPRICORN, CANCER)])
def test_arudha_with_its_exceptions(sign, lord, pada):
    assert jaimini.arudha(sign, lord) == pada


def test_running_chara_dasha_nests(person):
    now = datetime(2026, 12, 26, tzinfo=timezone.utc)
    d = jaimini.running_chara_dasha(person, now)
    assert d["mahadasha"]["start"] <= d["antardasha"]["start"] <= "2026-12-26" <= d["antardasha"]["end"] <= d["mahadasha"]["end"]


def test_star_lords_follow_vimshottari():
    assert [synthesis.star_lord(n) for n in (0, 3, 7, 26)] == ["Ketu", "Moon", "Saturn", "Mercury"]


def test_graha_drishti():
    assert synthesis.aspects_sign("Mars", ARIES, CANCER) and synthesis.aspects_sign("Saturn", ARIES, GEMINI)
    assert synthesis.aspects_sign("Jupiter", ARIES, LEO) and synthesis.aspects_sign("Venus", ARIES, LIBRA)
    assert not synthesis.aspects_sign("Venus", ARIES, CANCER) and not synthesis.aspects_sign("Rahu", ARIES, LIBRA)


@pytest.mark.parametrize("topic", synthesis.TOPICS)
def test_every_topic_gives_three_views(person, delhi, topic):
    now = datetime(2026, 12, 26, tzinfo=timezone.utc)
    daily = transits.daily(person, date(2026, 12, 26), delhi)
    r = synthesis.combine(person, topic, daily["dasha"], jaimini.running_chara_dasha(person, now), daily["transits"])
    for view in ("parashari", "jaimini", "nakshatra"):
        balance = len(r[view]["supports"]) - len(r[view]["challenges"])
        assert r[view]["lean"] == ("supportive" if balance >= 2 else "challenging" if balance <= -2 else "mixed")
    assert r["agreement"]


def test_unknown_birth_time_leaves_only_the_nakshatra_view(delhi):
    c = charts.calculate(date(1990, 5, 15), None, delhi)
    daily = transits.daily(c, date(2026, 12, 26), delhi)
    r = synthesis.combine(c, "career", None, None, daily["transits"])
    assert "parashari" not in r and "jaimini" not in r and "divisional" not in r and "provisional" in r["agreement"]
    assert jaimini.summary(c, datetime.now(timezone.utc)) is None and jaimini.as_text(c) == ""
