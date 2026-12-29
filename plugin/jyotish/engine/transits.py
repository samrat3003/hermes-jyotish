"""Transits (gochara) read against a birth chart."""
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from . import constants as C
from . import ephemeris as eph
from . import panchang
from .chart import NAK, house_from, running_dasha
from .places import Place


def tara(natal_nakshatra: int, current: int) -> dict:
    number = (current - natal_nakshatra) % 27 % 9 + 1
    return {"number": number, "name": C.TARAS[number - 1], "favourable": number not in C.BAD_TARAS}


def sade_sati(saturn_sign: int, moon_sign: int) -> str:
    return {12: "Sade Sati, first phase (Saturn 12th from Moon)", 1: "Sade Sati, peak phase (Saturn on Moon sign)",
            2: "Sade Sati, last phase (Saturn 2nd from Moon)", 4: "Ardhashtama Shani (Saturn 4th from Moon)",
            8: "Ashtama Shani (Saturn 8th from Moon)"}.get(house_from(saturn_sign, moon_sign), "none")


def next_sign_change(planet: str, jd: float, days: int = 1000) -> dict | None:
    """First sign change after jd, allowing for retrograde motion."""
    sign = int(eph.longitude(planet, jd) // 30)
    step = 1 if planet in ("Sun", "Mercury", "Venus", "Mars") else 4
    for n in range(step, days, step):
        if int(eph.longitude(planet, jd + n) // 30) != sign:
            low, high = jd + n - step, jd + n
            for _ in range(20):
                mid = (low + high) / 2
                low, high = (mid, high) if int(eph.longitude(planet, mid) // 30) == sign else (low, mid)
            to = int(eph.longitude(planet, high) // 30)
            return {"date": eph.from_jd(high).date().isoformat(), "to": C.SIGNS[to], "sign_index": to, "jd": high}
    return None


def transits(chart: dict, jd: float) -> dict:
    natal, moon_sign = chart["planets"], chart["planets"]["Moon"]["sign_index"]
    lagna_sign = chart["lagna"]["sign_index"] if chart["time_known"] else None
    rows = {}
    for planet in C.PLANETS:
        lon, speed = eph.position(planet, jd)
        sign = int(lon // 30)
        from_moon = house_from(sign, moon_sign)
        row = {"sign": C.SIGNS[sign], "degree": round(lon % 30, 1), "nakshatra": C.NAKSHATRAS[int(lon // NAK)],
               "retrograde": speed < 0 and planet not in ("Rahu", "Ketu"), "house_from_moon": from_moon,
               "supportive_from_moon": from_moon in C.GOCHARA_GOOD[planet]}
        if lagna_sign is not None:
            row["house_from_lagna"] = house_from(sign, lagna_sign)
            if planet in C.SEVEN:
                row["ashtakavarga_bindus"] = chart["ashtakavarga"][planet][sign]
        touching = [p for p, n in natal.items() if abs((lon - n["longitude"] + 180) % 360 - 180) <= 3]
        if lagna_sign is not None and abs((lon - chart["lagna"]["longitude"] + 180) % 360 - 180) <= 3:
            touching.append("Lagna")
        if touching:
            row["within_3_degrees_of_natal"] = touching
        if planet in ("Jupiter", "Saturn", "Rahu", "Mars", "Sun"):
            move = next_sign_change(planet, jd)
            row["next_sign"] = move and {k: move[k] for k in ("date", "to")}
        rows[planet] = row
    return rows


def daily(chart: dict, on: date, place: Place, at: datetime | None = None) -> dict:
    """Everything a daily brief needs: panchang, transits, running dasha, tara bala and chandra bala.

    Transits are for `at`, or for sunrise when only a date is asked about."""
    day = panchang.day(on, place)
    jd = eph.to_jd(at) if at else day.sunrise
    natal_moon = chart["planets"]["Moon"]
    moon_lon = eph.longitude("Moon", jd)
    from_moon = house_from(int(moon_lon // 30), natal_moon["sign_index"])
    almanac = day.summary()
    noon = datetime.combine(on, time(12), ZoneInfo(place.tz))
    return {
        "transits_calculated_for": eph.from_jd(jd, day.tz).isoformat(),
        "panchang": {k: v for k, v in almanac.items() if k != "hora"},
        "transits": transits(chart, jd),
        "dasha": running_dasha(chart, at or noon),
        "tara_bala": tara(natal_moon["nakshatra_index"], int(moon_lon // NAK)),
        "chandra_bala": {"house_from_natal_moon": from_moon, "favourable": from_moon in (1, 3, 6, 7, 10, 11),
                         "chandrashtama": from_moon == 8},
        "saturn": sade_sati(int(eph.longitude("Saturn", jd) // 30), natal_moon["sign_index"]),
    }


def local_today(place: Place, now: datetime | None = None) -> date:
    return (now or datetime.now(ZoneInfo(place.tz))).astimezone(ZoneInfo(place.tz)).date()


