"""Birth chart: positions, whole-sign houses, D9/D10, Vimshottari dasha, ashtakavarga, yogas and doshas."""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from . import constants as C
from . import ephemeris as eph
from .places import Place

NAK = 360 / 27
YEAR = 365.25
COMBUST = {"Moon": 12, "Mars": 17, "Mercury": 14, "Jupiter": 11, "Venus": 10, "Saturn": 15}


class BirthTimeError(ValueError):
    pass


def birth_moment(on: date, at: time, tz: str, fold: int | None = None) -> datetime:
    """Local birth time to an exact instant, refusing clock times a DST change skipped or repeated."""
    zone = ZoneInfo(tz)
    first, second = (datetime.combine(on, at, zone).replace(fold=f) for f in (0, 1))
    if first.utcoffset() != second.utcoffset():
        if first.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None) != first.replace(tzinfo=None):
            raise BirthTimeError(f"{at:%H:%M} did not exist on {on} in {tz}: the clocks went forward. "
                                 "Check the birth time.")
        if fold is None:
            raise BirthTimeError(f"{at:%H:%M} happened twice on {on} in {tz}: the clocks went back. "
                                 "Ask whether it was the first or the second, then pass clock_repeat.")
        return second if fold else first
    return first


def house_from(sign: int, reference: int) -> int:
    return (sign - reference) % 12 + 1


def navamsa(lon: float) -> int:
    return int(lon * 9 // 30) % 12


def dasamsa(lon: float) -> int:
    sign, part = int(lon // 30), int(lon % 30 // 3)
    return (sign + part + (8 if sign % 2 else 0)) % 12


def dignity(planet: str, lon: float) -> str:
    sign, degree = int(lon // 30), lon % 30
    if planet in ("Rahu", "Ketu"):
        return ""
    sign_mt, low, high = C.MOOLATRIKONA[planet]
    if sign == sign_mt and low <= degree < high and not (planet == "Moon" and degree < 3):
        return "moolatrikona"
    if sign == C.EXALTATION[planet]:
        return "exalted"
    if sign == (C.EXALTATION[planet] + 6) % 12:
        return "debilitated"
    lord = C.SIGN_LORDS[sign]
    if lord == planet:
        return "own sign"
    if lord in C.FRIENDS[planet]:
        return "friendly sign"
    return "enemy sign" if lord in C.ENEMIES[planet] else "neutral sign"


def planet_row(planet: str, jd: float, sun: float, reference: int | None) -> dict:
    lon, speed = eph.position(planet, jd)
    sign, nak = int(lon // 30), int(lon // NAK)
    gap = abs((lon - sun + 180) % 360 - 180)
    retro = speed < 0 and planet not in ("Rahu", "Ketu")
    limit = {"Mercury": 12, "Venus": 8}.get(planet, COMBUST.get(planet, 0)) if retro else COMBUST.get(planet, 0)
    return {"longitude": round(lon, 4), "sign_index": sign, "sign": C.SIGNS[sign], "degree": round(lon % 30, 2),
            "nakshatra_index": nak, "nakshatra": C.NAKSHATRAS[nak], "pada": int(lon % NAK // (NAK / 4)) + 1,
            "house": house_from(sign, reference) if reference is not None else None,
            "retrograde": retro, "combust": gap < limit, "dignity": dignity(planet, lon),
            "navamsa_sign": C.SIGNS[navamsa(lon)], "dasamsa_sign": C.SIGNS[dasamsa(lon)]}


def dashas(moon_lon: float, born: datetime) -> list[dict]:
    """Vimshottari maha and antar periods covering 120 years from birth."""
    lord_index = int(moon_lon // NAK) % 9
    elapsed = moon_lon % NAK / NAK
    start = born - timedelta(days=elapsed * C.DASHA_YEARS[C.DASHA_ORDER[lord_index]] * YEAR)
    periods = []
    for i in range(10):
        lord = C.DASHA_ORDER[(lord_index + i) % 9]
        end = start + timedelta(days=C.DASHA_YEARS[lord] * YEAR)
        periods.append({"lord": lord, "start": start, "end": end})
        start = end
    return periods


def divide(period: dict) -> list[dict]:
    """Sub-periods of any Vimshottari period, starting from its own lord."""
    first, start = C.DASHA_ORDER.index(period["lord"]), period["start"]
    length, parts = period["end"] - period["start"], []
    for i in range(9):
        lord = C.DASHA_ORDER[(first + i) % 9]
        end = start + length * (C.DASHA_YEARS[lord] / 120)
        parts.append({"lord": lord, "start": start, "end": end})
        start = end
    return parts


def running_dasha(chart: dict, at: datetime) -> dict | None:
    """Maha, antar and pratyantar lords running at an instant, plus the next antardasha."""
    if not chart["time_known"]:
        return None
    level = dashas(chart["planets"]["Moon"]["longitude"], datetime.fromisoformat(chart["birth"]["utc"]))
    found, show = {}, lambda p: {"lord": p["lord"], "start": f"{p['start']:%Y-%m-%d}", "end": f"{p['end']:%Y-%m-%d}"}
    for name in ("mahadasha", "antardasha", "pratyantardasha"):
        current = next((i for i, p in enumerate(level) if p["start"] <= at < p["end"]), None)
        if current is None:
            return None
        found[name] = show(level[current])
        if name == "antardasha" and current + 1 < len(level):
            found["next_antardasha"] = show(level[current + 1])
        level = divide(level[current])
    return found


def ashtakavarga(signs: dict[str, int]) -> dict:
    """Bindus per sign (Aries first) for each planet, and the sarvashtakavarga total."""
    table = {}
    for planet, rules in C.ASHTAKA.items():
        row = [0] * 12
        for reference, houses in rules.items():
            for house in houses:
                row[(signs[reference] + house - 1) % 12] += 1
        table[planet] = row
    table["Sarva"] = [sum(row[i] for row in table.values()) for i in range(12)]
    return table


def mangal_dosha(planets: dict, lagna_sign: int | None) -> dict:
    """Mars in 1, 2, 4, 7, 8 or 12 from the lagna or Moon, with the common cancellation of a strong Mars."""
    mars, moon = planets["Mars"], planets["Moon"]
    references = {"Moon": moon["sign_index"]} | ({"lagna": lagna_sign} if lagna_sign is not None else {})
    hits = {ref: house_from(mars["sign_index"], sign) for ref, sign in references.items()}
    hits = {ref: house for ref, house in hits.items() if house in (1, 2, 4, 7, 8, 12)}
    softened = mars["dignity"] in ("exalted", "own sign", "moolatrikona")
    return {"present": bool(hits), "from": hits, "softened": bool(hits) and softened,
            "note": "Mars is in its own or exaltation sign, which many texts treat as cancelling the dosha."
            if hits and softened else ""}


def yogas(planets: dict, lagna_sign: int | None) -> list[str]:
    """A short list of well-defined classical yogas. Absence here does not mean absence of every yoga."""
    sign = {p: row["sign_index"] for p, row in planets.items()}
    found = []
    if house_from(sign["Jupiter"], sign["Moon"]) in (1, 4, 7, 10):
        found.append("Gaja Kesari: Jupiter in a kendra from the Moon")
    if sign["Sun"] == sign["Mercury"]:
        found.append("Budha Aditya: Sun and Mercury together")
    if sign["Moon"] == sign["Mars"]:
        found.append("Chandra Mangala: Moon and Mars together")
    neighbours = [p for p in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn")
                  if house_from(sign[p], sign["Moon"]) in (2, 12)]
    if not neighbours:
        found.append("Kemadruma: no planet in the 2nd or 12th from the Moon (often modified by other factors)")
    if lagna_sign is None:
        return found
    house = {p: house_from(s, lagna_sign) for p, s in sign.items()}
    names = {"Mars": "Ruchaka", "Mercury": "Bhadra", "Jupiter": "Hamsa", "Venus": "Malavya", "Saturn": "Shasha"}
    for planet, name in names.items():
        if house[planet] in (1, 4, 7, 10) and planets[planet]["dignity"] in ("exalted", "own sign", "moolatrikona"):
            found.append(f"{name} (Pancha Mahapurusha): strong {planet} in a kendra")
    lord = lambda h: C.SIGN_LORDS[(lagna_sign + h - 1) % 12]
    pairs = {tuple(sorted((lord(k), lord(t)))) for k in (1, 4, 7, 10) for t in (5, 9) if lord(k) != lord(t)}
    found += [f"Raja yoga: {a} and {b}, kendra and trikona lords, together in house {house[a]}"
              for a, b in sorted(pairs) if sign[a] == sign[b]]
    found += [f"Yogakaraka: {p} rules both a kendra and a trikona" for p in C.SEVEN
              if p in {lord(h) for h in (4, 7, 10)} and p in {lord(h) for h in (5, 9)}]
    return found


def calculate(on: date, at: time | None, place: Place, fold: int | None = None) -> dict:
    """The full birth chart as plain JSON data. Without a time, nothing that depends on the time is given."""
    known = at is not None
    born = birth_moment(on, at or time(12), place.tz, fold)
    jd = eph.to_jd(born)
    lagna_lon = eph.lagna(jd, place.lat, place.lon) if known else None
    lagna_sign = int(lagna_lon // 30) if known else None
    sun = eph.longitude("Sun", jd)
    planets = {p: planet_row(p, jd, sun, lagna_sign) for p in C.PLANETS}
    chart = {
        "birth": {"date": on.isoformat(), "time": f"{at:%H:%M:%S}" if known else None, "place": place.as_dict(),
                  "utc": born.astimezone(timezone.utc).isoformat(), "utc_offset": born.strftime("%z")},
        "time_known": known,
        "settings": {"ayanamsa": "Lahiri", "ayanamsa_degrees": round(eph.ayanamsa(jd), 4), "nodes": "mean",
                     "houses": "whole sign", "dasha_year_days": YEAR},
        "planets": planets, "yogas": yogas(planets, lagna_sign),
        "mangal_dosha": mangal_dosha(planets, lagna_sign), "warnings": [],
    }
    if not known:
        for p in planets.values():
            del p["navamsa_sign"], p["dasamsa_sign"]
        midnight = datetime.combine(on, time(0), ZoneInfo(place.tz))
        ends = [eph.longitude("Moon", eph.to_jd(midnight) + d) for d in (0, 1)]
        chart["warnings"].append("Birth time unknown: positions are for noon. Lagna, houses, divisional charts, "
                                 "dashas and ashtakavarga are left out.")
        for label, size in (("sign", 30), ("nakshatra", NAK)):
            if int(ends[0] // size) != int(ends[1] // size):
                chart["warnings"].append(f"The Moon changed {label} that day, so its {label} is uncertain.")
        return chart
    chart["lagna"] = {"longitude": round(lagna_lon, 4), "sign_index": lagna_sign, "sign": C.SIGNS[lagna_sign],
                      "degree": round(lagna_lon % 30, 2), "nakshatra": C.NAKSHATRAS[int(lagna_lon // NAK)],
                      "pada": int(lagna_lon % NAK // (NAK / 4)) + 1, "navamsa_sign": C.SIGNS[navamsa(lagna_lon)]}
    if min(lagna_lon % 30, 30 - lagna_lon % 30) < 1:
        chart["warnings"].append("The lagna is within 1 degree of a sign boundary: a few minutes' error in the "
                                 "birth time would change every house.")
    chart["houses"] = [{"house": h + 1, "sign": C.SIGNS[(lagna_sign + h) % 12],
                        "lord": C.SIGN_LORDS[(lagna_sign + h) % 12],
                        "lord_in_house": planets[C.SIGN_LORDS[(lagna_sign + h) % 12]]["house"],
                        "planets": [p for p in C.PLANETS if planets[p]["house"] == h + 1]} for h in range(12)]
    chart["ashtakavarga"] = ashtakavarga({p: planets[p]["sign_index"] for p in C.SEVEN} | {"Lagna": lagna_sign})
    chart["mahadashas"] = [{"lord": p["lord"], "start": f"{p['start']:%Y-%m-%d}", "end": f"{p['end']:%Y-%m-%d}"}
                           for p in dashas(planets["Moon"]["longitude"], born)]
    return chart


def as_text(name: str, chart: dict) -> str:
    """A readable chart for Telegram and for chart.md."""
    birth, place = chart["birth"], chart["birth"]["place"]
    lines = [f"Birth chart: {name}", f"{birth['date']} {birth['time'] or '(time unknown)'} "
             f"(UTC{birth['utc_offset'][:3]}:{birth['utc_offset'][3:5]}), {place['label']}", ""]
    if chart["time_known"]:
        asc = chart["lagna"]
        lines.append(f"Lagna: {asc['sign']} {asc['degree']:.1f}°, {asc['nakshatra']} pada {asc['pada']}")
    moon = chart["planets"]["Moon"]
    lines += [f"Rashi: {moon['sign']}", f"Janma nakshatra: {moon['nakshatra']} pada {moon['pada']}", "", "Planets"]
    for planet, row in chart["planets"].items():
        marks = [m for m in (row["dignity"], "retrograde" if row["retrograde"] else "",
                             "combust" if row["combust"] else "") if m]
        house = f", house {row['house']}" if row["house"] else ""
        lines.append(f"• {planet}: {row['sign']} {row['degree']:.1f}°{house}" + (f" ({', '.join(marks)})" if marks else ""))
    if chart["yogas"]:
        lines += ["", "Yogas"] + [f"• {y}" for y in chart["yogas"]]
    if chart["time_known"]:
        lines += ["", "Mahadashas"] + [f"• {d['lord']}: {d['start']} to {d['end']}" for d in chart["mahadashas"]]
    return "\n".join(lines + ([""] + [f"Note: {w}" for w in chart["warnings"]] if chart["warnings"] else [])) + "\n"
