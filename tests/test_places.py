import pytest

from jyotish.engine import places


@pytest.mark.parametrize("query, tz, lat", [
    ("Vijayawada, Andhra Pradesh, India", "Asia/Kolkata", 16.5), ("Bezawada, India", "Asia/Kolkata", 16.5),
    ("విజయవాడ", "Asia/Kolkata", 16.5), ("Springfield, IL, USA", "America/Chicago", 39.8),
    ("Hyderabad, Telangana", "Asia/Kolkata", 17.4), ("London, UK", "Europe/London", 51.5),
    ("Toronto, Ontario, Canada", "America/Toronto", 43.7), ("New Delhi", "Asia/Kolkata", 28.6)])
def test_find(query, tz, lat):
    place = places.find(query)
    assert place.tz == tz and place.lat == pytest.approx(lat, abs=0.3)


def test_ambiguous_place_lists_candidates():
    with pytest.raises(places.PlaceError) as error:
        places.find("Springfield")
    assert len(error.value.candidates) > 1


def test_wrong_state_and_unknown_town_are_not_guessed():
    for query in ("Vijayawada, Kerala, India", "Qwxyzville", " , "):
        with pytest.raises(places.PlaceError):
            places.find(query)


def test_coordinates_are_validated():
    assert places.from_coordinates("Farm", 16.1, 80.2, "Asia/Kolkata").lat == 16.1
    for lat, tz in ((99, "Asia/Kolkata"), (16, "IST")):
        with pytest.raises(places.PlaceError):
            places.from_coordinates("x", lat, 80, tz)
