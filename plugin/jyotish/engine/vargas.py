"""Parashari divisional charts (vargas), worked out from a saved birth chart. Houses are whole signs from each
chart's own lagna."""
from datetime import datetime

from . import constants as C
from . import ephemeris as eph
from .chart import dasamsa, house_from, navamsa


def _odd(sign: int) -> bool:
    return sign % 2 == 0  # Aries is index 0 and counts as odd


def _split(lon: float, parts: int) -> tuple[int, int]:
    """Birth-chart sign, and which equal part of it, both from 0."""
    return int(lon // 30) % 12, min(int(lon % 30 * parts / 30), parts - 1)


def hora(lon):
    sign, part = _split(lon, 2)
    return 4 if _odd(sign) == (part == 0) else 3


def drekkana(lon):
    sign, part = _split(lon, 3)
    return (sign + 4 * part) % 12


def chaturthamsa(lon):
    sign, part = _split(lon, 4)
    return (sign + 3 * part) % 12


def saptamsa(lon):
    sign, part = _split(lon, 7)
    return (sign + part + (0 if _odd(sign) else 6)) % 12


def dwadasamsa(lon):
    sign, part = _split(lon, 12)
    return (sign + part) % 12


def chaturvimsamsa(lon):
    sign, part = _split(lon, 24)
    return ((4 if _odd(sign) else 3) + part) % 12


def shashtiamsa(lon):
    sign, part = _split(lon, 60)
    return (sign + part) % 12


# code: (name, what it is read for, function)
VARGAS = {"D2": ("Hora", "money", hora), "D3": ("Drekkana", "siblings", drekkana),
          "D4": ("Chaturthamsa", "home and property", chaturthamsa), "D7": ("Saptamsa", "children", saptamsa),
          "D9": ("Navamsa", "marriage and inner strength", navamsa), "D10": ("Dasamsa", "career", dasamsa),
          "D12": ("Dwadasamsa", "parents", dwadasamsa), "D24": ("Chaturvimsamsa", "education", chaturvimsamsa),
          "D60": ("Shashtiamsa", "fine detail; needs a birth time exact to the minute", shashtiamsa)}
NEAR_MINUTES = 5


def sign_dignity(planet: str, sign: int) -> str:
    """Strength from the sign alone, since a divisional chart has no degrees."""
    if planet in ("Rahu", "Ketu"):
        return ""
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


def vargottama(chart: dict) -> list[str]:
    """Planets, and the lagna, in the same sign in D1 and D9."""
    points = {p: r["longitude"] for p, r in chart["planets"].items()} | {"Lagna": chart["lagna"]["longitude"]}
    return [p for p, lon in points.items() if navamsa(lon) == int(lon // 30)]


def lagna_margin(chart: dict, code: str, limit: int = 15) -> dict:
    """Minutes the birth time could be earlier or later before this chart's lagna changes, looking up to `limit`."""
    place, find = chart["birth"]["place"], VARGAS[code][2]
    born = eph.to_jd(datetime.fromisoformat(chart["birth"]["utc"]))
    at = lambda minutes: find(eph.lagna(born + minutes / 1440, place["lat"], place["lon"]))
    now = at(0)
    changes = lambda way: next((m for m in range(1, limit + 1) if at(way * m) != now), None)
    return {"earlier": changes(-1), "later": changes(1)}


def varga(chart: dict, code: str) -> dict:
    name, topic, find = VARGAS[code]
    lagna = find(chart["lagna"]["longitude"])
    planets = {}
    for planet, row in chart["planets"].items():
        sign = find(row["longitude"])
        planets[planet] = {"sign_index": sign, "sign": C.SIGNS[sign], "house": house_from(sign, lagna),
                           "dignity": sign_dignity(planet, sign)}
    result = {"name": name, "read_for": topic, "lagna_index": lagna, "lagna": C.SIGNS[lagna], "planets": planets}
    if code == "D2":  # only two signs exist here, so houses and dignity mean nothing
        for row in planets.values():
            row["hora_of"] = "Sun" if row.pop("sign_index") == 4 else "Moon"
            del row["house"], row["dignity"]
    margin = lagna_margin(chart, code)
    near = [m for m in margin.values() if m and m <= NEAR_MINUTES]
    if near:
        result["warning"] = (f"The {code} lagna would change if the birth time were {min(near)} minute"
                             f"{'' if min(near) == 1 else 's'} off, so its houses are only as good as the birth time.")
    return result


def all_vargas(chart: dict) -> dict | None:
    """Compact form of every divisional chart. None without a birth time."""
    if not chart["time_known"]:
        return None
    charts = {}
    for code in VARGAS:
        full = varga(chart, code)
        charts[code] = {"name": full["name"], "read_for": full["read_for"], "lagna": full["lagna"],
                        "planets": {p: _cell(r) for p, r in full["planets"].items()}}
        if "warning" in full:
            charts[code]["warning"] = full["warning"]
    return {"vargottama": vargottama(chart), "charts": charts}


def _cell(row: dict) -> str:
    if "hora_of" in row:
        return f"{row['hora_of']}'s hora"
    marks = f" ({row['dignity']})" if row["dignity"] not in ("", "neutral sign") else ""
    return f"{row['sign']}, house {row['house']}{marks}"


def as_text(chart: dict, codes=("D9", "D10")) -> str:
    if not chart["time_known"]:
        return ""
    lines = []
    for code in codes:
        full = varga(chart, code)
        lines += ["", f"{code} {full['name']} ({full['read_for']})", f"• Lagna: {full['lagna']}"]
        lines += [f"• {p}: {_cell(r)}" for p, r in full["planets"].items()]
        if "warning" in full:
            lines.append(f"Note: {full['warning']}")
    if "D9" in codes:
        lines += ["", f"Vargottama: {', '.join(vargottama(chart)) or 'none'}"]
    return "\n".join(lines) + "\n"
