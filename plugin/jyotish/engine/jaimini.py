"""Jaimini factors, worked out from a saved birth chart: chara karakas, karakamsha, arudha padas, rashi drishti
and Chara dasha. Follows K. N. Rao's method: seven karakas, and years counted to the sign's lord less one."""
from datetime import datetime, timedelta

from . import constants as C
from .chart import YEAR, house_from, navamsa

KARAKAS = {"AK": "Atmakaraka (self)", "AmK": "Amatyakaraka (career)", "BK": "Bhratrikaraka (siblings)",
           "MK": "Matrikaraka (mother, home)", "PK": "Putrakaraka (children)", "GK": "Gnatikaraka (rivals, illness)",
           "DK": "Darakaraka (spouse)"}
DIRECT = {0, 1, 2, 6, 7, 8}  # signs counted forward; the other six are counted backward
CO_LORDS = {7: ("Mars", "Ketu"), 10: ("Saturn", "Rahu")}


def karakas(chart: dict) -> dict[str, str]:
    """The seven planets ranked by degrees travelled within their sign, highest first."""
    ranked = sorted(C.SEVEN, key=lambda p: chart["planets"][p]["longitude"] % 30, reverse=True)
    return dict(zip(KARAKAS, ranked))


def aspected_signs(sign: int) -> set[int]:
    """Rashi drishti: movable and fixed signs aspect each other except the adjacent one; dual signs aspect dual signs."""
    if sign % 3 == 2:
        return {(sign + n) % 12 for n in (3, 6, 9)}
    return {(sign + n) % 12 for n in ((4, 7, 10) if sign % 3 == 0 else (2, 5, 8))}


def arudha(sign: int, lord_sign: int) -> int:
    """Pada of a house: as far from the lord as the lord is from the house, with the 1st/7th exception."""
    pada = (2 * lord_sign - sign) % 12
    return (pada + 9) % 12 if (pada - sign) % 12 in (0, 6) else pada


def padas(chart: dict) -> dict[str, int]:
    """Sign index of each pada: AL for the lagna, A2 to A11, and UL for the 12th house."""
    lagna, result = chart["lagna"]["sign_index"], {}
    for house in range(1, 13):
        sign = (lagna + house - 1) % 12
        name = {1: "AL", 12: "UL"}.get(house, f"A{house}")
        result[name] = arudha(sign, chart["planets"][C.SIGN_LORDS[sign]]["sign_index"])
    return result


def dasha_years(sign: int, planets: dict) -> int:
    """Length of a sign's Chara dasha in years, from 1 to 12."""
    at = {p: row["sign_index"] for p, row in planets.items()}
    lords = [C.SIGN_LORDS[sign]]
    if sign in CO_LORDS:
        lords = [p for p in CO_LORDS[sign] if at[p] != sign]  # a co-lord sitting in the sign gives way to the other
        # Otherwise the stronger one: more planets beside it, then the higher degree in its sign.
        lords.sort(key=lambda p: (sum(s == at[p] for s in at.values()), planets[p]["longitude"] % 30), reverse=True)
    if not lords:
        return 12
    gap = (at[lords[0]] - sign) % 12 if sign in DIRECT else (sign - at[lords[0]]) % 12
    return gap or 12


def dasha_step(lagna: int) -> int:
    """+1 when the signs run forward, -1 when backward: decided by the sign in the 9th house."""
    return 1 if (lagna + 8) % 12 in DIRECT else -1


def chara_dashas(chart: dict, cycles: int = 2) -> list[dict]:
    lagna, start = chart["lagna"]["sign_index"], datetime.fromisoformat(chart["birth"]["utc"])
    step, periods = dasha_step(lagna), []
    for n in range(12 * cycles):
        sign = (lagna + step * n) % 12
        end = start + timedelta(days=dasha_years(sign, chart["planets"]) * YEAR)
        periods.append({"sign": sign, "start": start, "end": end})
        start = end
    return periods


def antardashas(period: dict, step: int) -> list[dict]:
    """Twelve equal parts, from the sign after the dasha sign round to the dasha sign itself."""
    part = (period["end"] - period["start"]) / 12
    return [{"sign": (period["sign"] + step * (n + 1)) % 12, "start": period["start"] + part * n,
             "end": period["start"] + part * (n + 1)} for n in range(12)]


def running_chara_dasha(chart: dict, at: datetime) -> dict | None:
    current = next((p for p in chara_dashas(chart) if p["start"] <= at < p["end"]), None)
    if current is None:
        return None
    parts = antardashas(current, dasha_step(chart["lagna"]["sign_index"]))
    index = next(i for i, p in enumerate(parts) if p["end"] > at)
    lagna = chart["lagna"]["sign_index"]
    show = lambda p: {"sign_index": p["sign"], "sign": C.SIGNS[p["sign"]], "house": house_from(p["sign"], lagna),
                      "start": f"{p['start']:%Y-%m-%d}", "end": f"{p['end']:%Y-%m-%d}"}
    found = {"mahadasha": show(current), "antardasha": show(parts[index])}
    if index < 11:
        found["next_antardasha"] = show(parts[index + 1])
    return found


def summary(chart: dict, at: datetime) -> dict | None:
    """Everything Jaimini for a reading. None without a birth time, since all of it rests on exact degrees."""
    if not chart["time_known"]:
        return None
    planets, who = chart["planets"], karakas(chart)
    karakamsha = navamsa(planets[who["AK"]]["longitude"])
    in_navamsa = {p: navamsa(row["longitude"]) for p, row in planets.items()}
    return {
        "chara_karakas": {k: {"planet": p, "meaning": KARAKAS[k], "sign": planets[p]["sign"],
                              "house": planets[p]["house"], "dignity": planets[p]["dignity"]} for k, p in who.items()},
        "karakamsha": {"sign": C.SIGNS[karakamsha], "house_in_birth_chart": house_from(karakamsha, chart["lagna"]["sign_index"]),
                       "navamsa_planets_by_house_from_it": {
                           h: found for h in range(1, 13)
                           if (found := [p for p, s in in_navamsa.items() if house_from(s, karakamsha) == h])}},
        "arudha_padas": {name: C.SIGNS[sign] for name, sign in padas(chart).items()},
        "chara_dasha": running_chara_dasha(chart, at),
    }


def as_text(chart: dict) -> str:
    if not chart["time_known"]:
        return ""
    who, spots = karakas(chart), padas(chart)
    lines = ["", "Jaimini"] + [f"• {KARAKAS[k]}: {p}" for k, p in who.items()]
    lines += [f"• Karakamsha: {C.SIGNS[navamsa(chart['planets'][who['AK']]['longitude'])]}",
              f"• Arudha Lagna: {C.SIGNS[spots['AL']]}", f"• Upapada: {C.SIGNS[spots['UL']]}", "", "Chara dashas"]
    lines += [f"• {C.SIGNS[p['sign']]}: {p['start']:%Y-%m-%d} to {p['end']:%Y-%m-%d}" for p in chara_dashas(chart, 1)]
    return "\n".join(lines) + "\n"
