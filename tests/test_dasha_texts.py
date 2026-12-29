"""Parashara's dasha results, and how each period uses them."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from jyotish.engine import constants as C
from jyotish.engine import dasha_texts as D
from jyotish.engine.service import Service
from jyotish.engine.store import Store

ME = "telegram-111"
RAVI = {"name": "Ravi Kumar", "birth_date": "1990-05-15", "birth_time": "10:30", "birth_place": "Vijayawada, India"}
TABLES = {"antar": D.ANTAR, "pratyantar": D.PRATYANTAR, "sookshma": D.SOOKSHMA}


@pytest.fixture
def service(tmp_path):
    s = Service(Store(tmp_path), now=lambda: datetime(2026, 12, 29, 9, tzinfo=timezone.utc))
    s.create_profile(ME, RAVI)
    return s


@pytest.mark.parametrize("name", TABLES)
def test_every_pair_has_a_result(name):
    assert set(TABLES[name]) == set(C.DASHA_ORDER)
    for main, row in TABLES[name].items():
        assert len(row.split("|")) == 9, main
        for sub in C.DASHA_ORDER:
            helps, strains = D.cell(TABLES[name], main, sub)
            assert helps or strains, (main, sub)
            assert all(p == p.strip() and p for p in helps + strains)


def test_mahadashas_and_phases_use_known_lords():
    assert set(D.MAHA) == set(C.DASHA_ORDER) and all(all(D.split(t)) for t in D.MAHA.values())
    assert {lord for pair in D.ANTAR_PHASE for lord in pair} | set(D.MAHA_PHASE) <= set(C.DASHA_ORDER)


@pytest.mark.parametrize("table, main, sub, side, words", [
    ("pratyantar", "Sun", "Jupiter", "helps", "rivals beaten"), ("pratyantar", "Rahu", "Jupiter", "helps", "money coming in"),
    ("pratyantar", "Jupiter", "Ketu", "strains", "water"), ("pratyantar", "Saturn", "Venus", "helps", "your own effort"),
    ("pratyantar", "Venus", "Mercury", "helps", "administrative"), ("sookshma", "Ketu", "Moon", "helps", "victory"),
    ("sookshma", "Mercury", "Venus", "helps", "water"), ("sookshma", "Venus", "Ketu", "strains", "savings"),
    ("antar", "Rahu", "Sun", "helps", "foreign travel"), ("antar", "Jupiter", "Saturn", "helps", "west"),
    ("antar", "Mercury", "Ketu", "strains", "vehicles")])
def test_results_sit_under_the_right_pair(table, main, sub, side, words):
    helps, strains = D.cell(TABLES[table], main, sub)
    assert any(words in p for p in (helps if side == "helps" else strains))


def test_nothing_frightening_is_stored():
    text = " ".join([*D.MAHA.values(), *D.ANTAR.values(), *D.PRATYANTAR.values(), *D.SOOKSHMA.values(), *D.ANTAR_PHASE.values()]).lower()
    for word in ("death", "die", "dying", "disease", "widow", "fatal", "tumor", "tumour", "leprosy", "prison", "caste", "brahmin", "suicide"):
        assert word not in text.replace("studies", ""), word


def test_no_phrase_is_the_tail_of_a_split_list():
    for table in TABLES.values():
        for main in table:
            for sub in C.DASHA_ORDER:
                for phrase in sum(D.cell(table, main, sub), []):
                    assert not phrase.startswith(("or ", "and ")), phrase
                    assert not (" or " in phrase and phrase.split(" or ")[0] in ("land", "children", "friends")), phrase


def test_placement_picks_the_side_that_applies():
    planets = {"Saturn": {"sign_index": 0}, "Venus": {"sign_index": 4}, "Mars": {"sign_index": 5}}
    assert D.placement(planets, "Venus", "Saturn", (2, 0, "x"))[0] == "helps"
    assert D.placement(planets, "Venus", "Saturn", (0, 1, "x"))[0] == "strains"
    side, why = D.placement(planets, "Mars", "Saturn", (1, 0, "strong"))
    assert side == "both" and "6th from Saturn" in why
    assert D.placement(planets, "Mars", "Mars", (0, 0, "")) == ("both", "neutral by sign and house")


def test_setting_describes_the_longer_periods_once(service):
    r = service.monthly(ME, {"name": "Ravi"})
    maha, antar = r["setting"]
    assert (maha["level"], maha["lords"], antar["level"], antar["lords"]) == ("mahadasha", "Rahu", "antardasha", "Rahu / Sun")
    assert antar["until"] == "2027-05-23" and antar["applies"] in ("helps", "strains", "both") and antar["why"]
    assert antar["helps"] and antar["strains"] and antar["activates"]


def test_each_period_carries_enough_to_write_from(service):
    r = service.monthly(ME, {"name": "Ravi"})
    for p in r["periods"]:
        assert set(p["parashara"]) <= {"helps", "strains"} and p["parashara"]
        assert p["activates"][0].startswith("sits in house") and "house_from_lagna" in p["lord_transit"]
    long = r["periods"][1]
    assert long["parashara"] == D.result(*D.cell(D.PRATYANTAR, "Sun", "Saturn"))
    assert long["parts"][1]["parashara"] == D.result(*D.cell(D.SOOKSHMA, "Saturn", "Mercury"))


def test_tone_weighs_the_chart_and_parashara_together(service):
    for p in service.monthly(ME, {"name": "Ravi"})["periods"]:
        for q in [p, *p.get("parts", [])]:
            points = {"favourable": 1, "difficult": -1, "mixed": 0}[q["chart_tone"]] + D.lean(q["parashara"])
            assert q["tone"] == ("favourable" if points > 0 else "difficult" if points < 0 else "mixed")


def test_named_months_get_the_same_detail_and_a_change_of_antardasha_shows(service):
    r = service.monthly(ME, {"name": "Ravi", "month": "2027-05"})
    assert all(p["parashara"] and p["activates"] for p in r["periods"])
    assert [s["lords"] for s in r["setting"] if s["level"] == "antardasha"] == ["Rahu / Sun", "Rahu / Moon"]


def test_answers_stay_a_reasonable_size(service):
    for n in range(0, 3000, 211):
        service.now = lambda: datetime(2024, 1, 5, tzinfo=timezone.utc) + timedelta(days=n)
        assert len(json.dumps(service.monthly(ME, {"name": "Ravi"}))) < 30000
