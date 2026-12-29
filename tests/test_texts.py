from datetime import date, time

import pytest

from jyotish.engine import chart as charts
from jyotish.engine import constants as C
from jyotish.engine import synthesis, texts

LONGITUDES = dict(Sun=130, Moon=200, Mars=70, Mercury=140, Jupiter=250, Venus=160, Saturn=300, Rahu=20, Ketu=200)


@pytest.fixture
def person(delhi):
    return charts.calculate(date(1990, 5, 15), time(10, 30), delhi)


def chart_with(**changes):
    """Only the planets named, each as a house or (house, dignity), plus the Sun and Moon out of the way in the 8th."""
    planets = {p: {"house": 0, "dignity": "neutral sign", "combust": False, "longitude": lon,
                   "sign_index": lon // 30} for p, lon in LONGITUDES.items()}
    chart = {"planets": {}}
    for planet, spec in changes.items():
        house, dignity = spec if isinstance(spec, tuple) else (spec, "neutral sign")
        chart["planets"][planet] = planets[planet] | {"house": house, "dignity": dignity}
    chart["planets"].setdefault("Sun", planets["Sun"] | {"house": 8})
    chart["planets"].setdefault("Moon", planets["Moon"] | {"house": 8})
    return chart


@pytest.mark.parametrize("book", [*texts.BOOKS, "Lal Kitab"])
def test_tables_are_complete_and_use_known_topics(book):
    for planet, row in (texts.BOOKS | {"Lal Kitab": texts.LAL_KITAB})[book].items():
        assert planet in C.PLANETS and len(row.split("|")) == 12, (book, planet)
        for house in range(1, 13):
            for word in row.split("|")[house - 1].split():
                assert word[-1] in "+-" and word[:-1] in synthesis.TOPICS, (book, planet, house, word)


def test_known_results():
    assert texts.effects("Phaladeepika", "Mercury", 10)["career"] == 1
    assert texts.effects("Phaladeepika", "Mars", 7)["marriage"] == -1
    assert texts.effects("The Rahu Ketu Experience", "Rahu", 9)["foreign_travel"] == 1
    assert texts.effects("Stri Jataka", "Rahu", 9) == {}


def test_same_reading_in_two_books_counts_once():
    v = texts.view(chart_with(Mars=7), "marriage", "female")
    assert v["challenges"] == ["Phaladeepika, Chamatkar Chintamani and Stri Jataka: Mars in house 7 strains marriage"]


@pytest.mark.parametrize("gender", [None, "male"])
def test_stri_jataka_is_only_for_women(gender, person):
    assert "Stri Jataka" not in texts.view(person, "marriage", gender)["books_used"]
    assert "Stri Jataka" in texts.view(person, "marriage", "female")["books_used"]


def test_strength_changes_the_reading():
    strong = texts.view(chart_with(Saturn=(7, "exalted")), "marriage")
    assert not strong["challenges"] and "softened" in strong["softened"][0]
    weak = texts.view(chart_with(Mercury=(10, "debilitated")), "career")
    assert not weak["supports"] and "weakened" in weak["softened"][0]


def test_conditional_first_house_results():
    assert texts.view(chart_with(Saturn=(1, "own sign")), "career")["supports"]
    assert texts.view(chart_with(Saturn=1), "money")["challenges"]
    waxing = chart_with(Moon=1)  # Moon 70 degrees ahead of the Sun
    assert texts.view(waxing, "money")["supports"]
    waxing["planets"]["Moon"]["longitude"] = 100
    assert texts.view(waxing, "money")["challenges"]


def test_books_that_disagree_are_named():
    assert texts.view(chart_with(Rahu=7), "marriage")["books_disagree_on"] == ["Rahu"]


def test_chamatkar_sign_exceptions():
    chart = chart_with(Moon=1)
    chart["planets"]["Moon"]["sign_index"] = 3
    read = lambda: texts.view(chart, "wellbeing")
    assert any("Chamatkar" in f for f in read()["supports"])
    chart["planets"]["Moon"]["sign_index"] = 6
    assert any("Chamatkar" in f for f in read()["challenges"])


def test_missing_chamatkar_readings_stay_blank():
    assert texts.effects("Chamatkar Chintamani", "Moon", 10) == {} == texts.effects("Chamatkar Chintamani", "Saturn", 4)


def test_lal_kitab_goes_by_house_and_ignores_sign_strength():
    good = texts.lal_kitab_view(chart_with(Saturn=(7, "debilitated")), "marriage")
    assert good["supports"] == ["Lal Kitab: Saturn in house 7 (its exalted house) helps marriage"]
    bad = texts.lal_kitab_view(chart_with(Jupiter=(10, "exalted")), "money")
    assert bad["challenges"] == ["Lal Kitab: Jupiter in house 10 (its debilitated house) strains money"]
    assert all(not texts.LAL_KITAB_STRONG[p] & texts.LAL_KITAB_WEAK[p] for p in C.PLANETS)


def test_lal_kitab_can_disagree_with_the_classical_books():
    chart = chart_with(Mars=7)
    assert texts.view(chart, "marriage")["challenges"] and texts.lal_kitab_view(chart, "marriage")["supports"]


def test_nothing_harmful_reaches_the_reader(person):
    banned = ("death", "die", "widow", "chast", "prostitut", "menses", "adulter", "barren", "short life", "kill")
    for topic in synthesis.TOPICS:
        for planet in C.PLANETS:
            for house in range(1, 13):
                v = texts.view(chart_with(**{planet: house}), topic, "female")
                lal = texts.lal_kitab_view(chart_with(**{planet: house}), topic)
                said = " ".join(v["supports"] + v["challenges"] + v["softened"] + lal["supports"] + lal["challenges"]).lower()
                assert not any(word in said for word in banned)


def view(supports, challenges):
    return {"supports": ["x"] * supports, "challenges": ["x"] * challenges}


def test_consolidation_weighs_and_reports_clashes():
    assert sum(synthesis.WEIGHTS.values()) == 100
    every = synthesis.consolidate({n: view(4, 0) for n in synthesis.WEIGHTS})
    assert (every["lean"], every["firmness"], every["against"]) == ("supportive", "firm", [])
    split = synthesis.consolidate({"parashari": view(0, 4), "divisional": view(0, 4), "texts": view(4, 0), "jaimini": view(2, 2)})
    assert split["lean"] == "challenging" and split["for"] == ["texts"] and split["firmness"] != "firm"
    quiet = synthesis.consolidate({"parashari": view(3, 0), "texts": view(0, 0)})
    assert quiet["weights_percent"] == {"parashari": 100}
    assert synthesis.consolidate({"texts": view(0, 0)})["firmness"] == "weak"


def test_one_fact_alone_is_never_firm():
    alone = synthesis.consolidate({"texts": view(1, 0)})
    assert (alone["balance"], alone["firmness"]) == (0.5, "moderate")
    mixed = synthesis.consolidate({"texts": view(1, 0), "parashari": view(1, 1)})
    assert mixed["firmness"] != "firm"
