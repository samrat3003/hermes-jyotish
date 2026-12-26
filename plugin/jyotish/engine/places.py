"""Offline place lookup over GeoNames towns (CC BY 4.0, geonames.org) with population above 1000."""
import sqlite3
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

_DB = Path(__file__).with_name("places.sqlite")
_COUNTRY_ALIASES = {"usa": "us", "united states of america": "us", "america": "us", "uk": "gb", "england": "gb",
                    "scotland": "gb", "wales": "gb", "bharat": "in", "uae": "ae"}
_REGION_ALIASES = {"ap": "andhra pradesh", "tg": "telangana", "ts": "telangana", "tn": "tamil nadu",
                   "up": "uttar pradesh", "mp": "madhya pradesh", "wb": "west bengal", "orissa": "odisha",
                   "uttaranchal": "uttarakhand", "new delhi": "delhi", "washington dc": "district of columbia"}


class PlaceError(ValueError):
    def __init__(self, message, candidates=()):
        super().__init__(message)
        self.candidates = list(candidates)


@dataclass(frozen=True)
class Place:
    label: str
    lat: float
    lon: float
    tz: str

    def as_dict(self):
        return asdict(self)


def fold(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text)
    return "".join(c for c in plain if unicodedata.category(c) != "Mn" or ord(c) > 0x36F).casefold().strip()


def from_coordinates(label: str, lat: float, lon: float, tz: str) -> Place:
    lat, lon = float(lat), float(lon)
    if not (-90 < lat < 90 and -180 <= lon <= 180):
        raise PlaceError("Latitude must be between -90 and 90, and longitude between -180 and 180.")
    try:
        ZoneInfo(tz)
    except Exception:
        raise PlaceError(f"'{tz}' is not an IANA time zone such as Asia/Kolkata.") from None
    return Place(label.strip() or f"{lat}, {lon}", lat, lon, tz)


def find(query: str) -> Place:
    """Resolve 'City, State, Country'. Raises PlaceError with candidates rather than guessing."""
    city, *qualifiers = [fold(p) for p in query.split(",") if p.strip()] or [""]
    if not city:
        raise PlaceError("A place name is needed, for example 'Vijayawada, Andhra Pradesh, India'.")
    with sqlite3.connect(f"file:{_DB}?mode=ro", uri=True) as db:
        rows = db.execute("SELECT c.name, region, cc, country, lat, lon, tz, pop FROM alias JOIN city c USING(id) "
                          "WHERE key = ? ORDER BY pop DESC", (city,)).fetchall()
        us_codes = _us_codes()
    rows = [r for r in rows if _fits(qualifiers, r, us_codes)]
    if not rows:
        raise PlaceError(f"No town found for '{query}'. Try a nearby larger town, another spelling, "
                         "or give latitude, longitude and time zone.")
    best = rows[0]
    if len(rows) > 1 and best[7] < 5 * rows[1][7]:
        raise PlaceError(f"More than one place matches '{query}'. Ask which one is meant.",
                         [f"{_label(r)} ({r[4]:.2f}, {r[5]:.2f}, {r[6]})" for r in rows[:6]])
    return Place(_label(best), best[4], best[5], best[6])


def _label(row):
    return ", ".join(p for p in (row[0], row[1], row[3]) if p)


def _fits(qualifiers, row, us_codes):
    if all(_matches(part, row, us_codes) for part in qualifiers):
        return True
    # Outside India and the US the data has no region names, so 'Toronto, Ontario, Canada' rests on the country.
    return not row[1] and _matches(qualifiers[-1], row, us_codes)


def _matches(part, row, us_codes):
    _, region, cc, country, *_ = row
    if part in (cc.lower(), fold(country)) or _COUNTRY_ALIASES.get(part) == cc.lower():
        return True
    if cc == "US" and us_codes.get(part) == fold(region):
        return True
    return bool(region) and _REGION_ALIASES.get(part, part) == fold(region)


def _us_codes():
    return dict(zip(
        "al ak az ar ca co ct de dc fl ga hi id il in ia ks ky la me md ma mi mn ms mo mt ne nv nh nj nm ny nc nd "
        "oh ok or pa ri sc sd tn tx ut vt va wa wv wi wy".split(),
        ["alabama", "alaska", "arizona", "arkansas", "california", "colorado", "connecticut", "delaware",
         "district of columbia", "florida", "georgia", "hawaii", "idaho", "illinois", "indiana", "iowa", "kansas",
         "kentucky", "louisiana", "maine", "maryland", "massachusetts", "michigan", "minnesota", "mississippi",
         "missouri", "montana", "nebraska", "nevada", "new hampshire", "new jersey", "new mexico", "new york",
         "north carolina", "north dakota", "ohio", "oklahoma", "oregon", "pennsylvania", "rhode island",
         "south carolina", "south dakota", "tennessee", "texas", "utah", "vermont", "virginia", "washington",
         "west virginia", "wisconsin", "wyoming"]))
