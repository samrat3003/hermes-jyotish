"""The running dasha lords and signs count in the Parashari and Jaimini scores."""
import copy
from datetime import date, datetime, time, timezone

import pytest

from jyotish.engine import chart as charts
from jyotish.engine import constants as C
from jyotish.engine import jaimini, synthesis


@pytest.fixture
def person(delhi):
    return charts.calculate(date(1990, 5, 15), time(10, 30), delhi)


def vimshottari(maha, antar, pratyantar="Moon"):
    return {level: {"lord": lord, "start": "2026-01-01", "end": "2027-01-01"}
            for level, lord in zip(("mahadasha", "antardasha", "pratyantardasha"), (maha, antar, pratyantar))}


def chara(maha, antar):
    return {level: {"sign_index": s, "sign": C.SIGNS[s], "end": "2027-01-01"}
            for level, s in (("mahadasha", maha), ("antardasha", antar))}


def set_planet(chart, planet, **row):
    chart = copy.deepcopy(chart)
    chart["planets"][planet] |= row
    return chart


def period_facts(view):
    return [[f for f in view[side] if "dasha" in f] for side in ("supports", "challenges")]


@pytest.mark.parametrize("dignity, house, combust, helps, strains", [
    ("exalted", 10, False, 1, 0), ("debilitated", 8, False, 0, 1), ("neutral sign", 5, False, 1, 0),
    ("neutral sign", 3, False, 0, 0), ("exalted", 8, False, 0, 0), ("neutral sign", 5, True, 0, 0),
    ("neutral sign", 2, True, 0, 1)])
def test_a_linked_lord_counts_once_by_strength_and_place(person, dignity, house, combust, helps, strains):
    chart = set_planet(person, "Sun", dignity=dignity, house=house, combust=combust)  # Sun signifies career
    good, bad = period_facts(synthesis.parashari(chart, "career", vimshottari("Moon", "Sun")))
    good, bad = ([f for f in facts if f.startswith("Sun, antardasha")] for facts in (good, bad))
    assert (len(good), len(bad)) == (helps, strains)


def test_a_strong_period_scores_above_a_weak_one(person):
    def balance(**row):
        view = synthesis.parashari(set_planet(person, "Rahu", **row), "career", vimshottari("Saturn", "Sun"))
        return len(view["supports"]) - len(view["challenges"])
    weak = synthesis.parashari(set_planet(person, "Sun", dignity="debilitated", house=8), "career", vimshottari("Sun", "Sun"))
    none = synthesis.parashari(set_planet(person, "Sun", dignity="debilitated", house=8), "career", None)
    assert len(weak["challenges"]) == len(none["challenges"]) + 2
    assert balance() == balance(house=8)  # a planet whose period is not running changes nothing


def test_a_lord_unrelated_to_the_topic_does_not_count(person):
    view = synthesis.parashari(person, "father", None)
    linked = {p for p in C.PLANETS if synthesis.parashari(person, "father", vimshottari(p, p))["active_now"]}
    for planet in set(C.PLANETS) - linked:
        assert period_facts(synthesis.parashari(person, "father", vimshottari(planet, planet))) == [[], []]
    assert linked and linked != set(C.PLANETS) and period_facts(view) == [[], []]


def test_pratyantardasha_is_for_timing_only(person):
    view = synthesis.parashari(person, "career", vimshottari("Moon", "Moon", "Sun"))
    assert any("Sun pratyantardasha" in f for f in view["active_now"])
    assert not any("pratyantardasha" in f for side in period_facts(view) for f in side)


def test_nodes_act_for_the_lord_of_their_sign(person):
    lord = C.SIGN_LORDS[(person["lagna"]["sign_index"] + 9) % 12]
    sign = next(s for s in range(12) if C.SIGN_LORDS[s] == lord)
    chart = set_planet(set_planet(person, "Rahu", sign_index=sign, house=5), lord, dignity="exalted", combust=False)
    view = synthesis.parashari(chart, "career", vimshottari("Rahu", "Rahu"))
    assert any(f.startswith("Rahu mahadasha") for f in view["active_now"])
    assert any(f.startswith("Rahu, mahadasha lord") for f in view["supports"])


def test_period_of_a_related_sixth_or_eighth_lord_is_not_scored_by_strength(person):
    # A strong 8th lord is not plainly good for marriage, so its period is reported and left unscored.
    checked = 0
    for topic in ("marriage", "wellbeing"):
        for planet in C.SEVEN:
            view = synthesis.parashari(person, topic, vimshottari(planet, planet))
            if any(f.endswith(("related house 6", "related house 8")) for f in view["active_now"]):
                checked += 1
                assert period_facts(view) == [[], []]
    assert checked


def test_chara_sign_is_judged_by_benefics_and_malefics(person):
    target = (person["lagna"]["sign_index"] + 9) % 12
    chart = copy.deepcopy(person)
    away = next(s for s in range(12) if s != target and target not in jaimini.aspected_signs(s))
    for row in chart["planets"].values():
        row["sign_index"] = away
    quiet = synthesis.jaimini_view(chart, "career", chara(target, target))
    assert period_facts(quiet) == [[], []]
    chart["planets"]["Jupiter"]["sign_index"] = target
    good, bad = period_facts(synthesis.jaimini_view(chart, "career", chara(target, target)))
    assert (len(good), len(bad)) == (2, 0) and "Jupiter" in good[0]
    chart["planets"]["Jupiter"]["sign_index"], chart["planets"]["Saturn"]["sign_index"] = away, target
    good, bad = period_facts(synthesis.jaimini_view(chart, "career", chara(target, target)))
    assert (len(good), len(bad)) == (0, 2) and "Saturn" in bad[0]


@pytest.mark.parametrize("topic", synthesis.TOPICS)
def test_periods_never_add_more_than_two_facts_to_a_view(person, topic):
    for year in range(1995, 2060, 5):
        at = datetime(year, 6, 1, tzinfo=timezone.utc)
        for view in (synthesis.parashari(person, topic, charts.running_dasha(person, at)),
                     synthesis.jaimini_view(person, topic, jaimini.running_chara_dasha(person, at))):
            assert sum(map(len, period_facts(view))) <= 2


def test_the_answer_changes_with_the_period(person):
    seen = {len(synthesis.parashari(person, "career", charts.running_dasha(person, datetime(y, 6, 1, tzinfo=timezone.utc)))["supports"])
            for y in range(1995, 2060, 3)}
    assert len(seen) > 1
