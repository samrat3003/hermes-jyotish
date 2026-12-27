import json
from datetime import date, time

import pytest

from jyotish.engine import chart as charts
from jyotish.engine import synthesis, vargas

ARIES, TAURUS, GEMINI, CANCER, LEO, VIRGO, LIBRA, SCORPIO, SAGITTARIUS, CAPRICORN, AQUARIUS, PISCES = range(12)


@pytest.fixture
def person(delhi):
    return charts.calculate(date(1990, 5, 15), time(10, 30), delhi)


@pytest.mark.parametrize("code, lon, sign", [
    ("D2", 5, LEO), ("D2", 20, CANCER), ("D2", 35, CANCER), ("D2", 50, LEO),
    ("D3", 5, ARIES), ("D3", 15, LEO), ("D3", 25, SAGITTARIUS),
    ("D4", 5, ARIES), ("D4", 10, CANCER), ("D4", 29, CAPRICORN),
    ("D7", 1, ARIES), ("D7", 29, LIBRA), ("D7", 31, SCORPIO),
    ("D9", 1, ARIES), ("D9", 31, CAPRICORN), ("D9", 61, LIBRA), ("D9", 91, CANCER),
    ("D10", 1, ARIES), ("D10", 31, CAPRICORN), ("D12", 1, ARIES), ("D12", 29, PISCES),
    ("D24", 1, LEO), ("D24", 31, CANCER), ("D60", 0.2, ARIES), ("D60", 0.7, TAURUS), ("D60", 29.9, PISCES)])
def test_signs_follow_the_parashari_rules(code, lon, sign):
    assert vargas.VARGAS[code][2](lon) == sign


@pytest.mark.parametrize("code", vargas.VARGAS)
def test_every_longitude_gives_a_sign(code):
    assert {vargas.VARGAS[code][2](n / 100) for n in range(36000)} <= set(range(12))


def test_houses_count_from_the_divisional_lagna(person):
    d9 = vargas.varga(person, "D9")
    assert d9["lagna"] == person["lagna"]["navamsa_sign"]
    for planet, row in d9["planets"].items():
        assert row["sign"] == person["planets"][planet]["navamsa_sign"]
        assert row["house"] == (row["sign_index"] - d9["lagna_index"]) % 12 + 1


def test_vargottama_means_same_sign_in_d1_and_d9(person):
    found = vargas.vargottama(person)
    for planet, row in person["planets"].items():
        assert (planet in found) == (row["sign"] == row["navamsa_sign"])


def test_margin_is_where_the_lagna_really_changes(person, delhi):
    margin = vargas.lagna_margin(person, "D9")
    later = margin["later"]
    assert later
    sign = lambda minute: charts.calculate(date(1990, 5, 15), time(10, minute), delhi)["lagna"]["navamsa_sign"]
    assert sign(30 + later) != sign(30) == sign(30 + later - 1)


def test_d60_is_nearly_always_flagged_and_never_used_for_topics(person):
    assert "warning" in vargas.varga(person, "D60")
    assert "D60" not in {code for code, _ in synthesis.TOPIC_VARGA.values()}
    assert set(synthesis.TOPIC_VARGA) == set(synthesis.TOPICS)


@pytest.mark.parametrize("topic", synthesis.TOPICS)
def test_each_topic_reads_its_own_chart(person, topic):
    view = synthesis.divisional_view(person, topic)
    assert view["chart"] == synthesis.TOPIC_VARGA[topic][0] and view["lean"] in ("supportive", "mixed", "challenging")
    assert ("hora" in view) == (topic == "money")


def test_unknown_birth_time_has_no_divisional_charts(delhi):
    c = charts.calculate(date(1990, 5, 15), None, delhi)
    assert vargas.all_vargas(c) is None and vargas.as_text(c) == ""


def test_all_vargas_is_plain_data(person):
    data = json.loads(json.dumps(vargas.all_vargas(person)))
    assert list(data["charts"]) == list(vargas.VARGAS) and "hora" in data["charts"]["D2"]["planets"]["Sun"]
