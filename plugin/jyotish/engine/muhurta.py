"""Muhurta search: windows where the panchang suits an activity and avoids the inauspicious kalas."""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from . import constants as C
from . import ephemeris as eph
from . import panchang
from .chart import house_from
from .places import Place
from .transits import tara

FIXED, MOVABLE, DUAL = {1, 4, 7, 10}, {0, 3, 6, 9}, {2, 5, 8, 11}
GOOD_TITHIS = {2, 3, 5, 7, 10, 11, 12, 13}
MAX_DAYS = 120


def _naks(*names):
    return {next(i for i, n in enumerate(C.NAKSHATRAS) if n == name) for name in names}


@dataclass(frozen=True)
class Rule:
    nakshatras: set
    weekdays: set  # Sunday = 0
    lagnas: set = field(default_factory=lambda: FIXED | DUAL)  # preferred, not required
    tithis: set = field(default_factory=lambda: GOOD_TITHIS)
    major: bool = False  # needs Jupiter and Venus visible, no Kharmas and no Adhika month
    avoid_chaturmas: bool = False
    night: bool = False


ACTIVITIES = {
    "marriage": Rule(_naks("Rohini", "Mrigashira", "Magha", "Uttara Phalguni", "Hasta", "Swati", "Anuradha", "Mula",
                           "Uttara Ashadha", "Uttara Bhadrapada", "Revati"), {0, 1, 3, 4, 5},
                     {2, 5, 6, 8}, major=True, avoid_chaturmas=True, night=True),
    "engagement": Rule(_naks("Rohini", "Mrigashira", "Uttara Phalguni", "Hasta", "Swati", "Anuradha",
                             "Uttara Ashadha", "Uttara Bhadrapada", "Revati"), {1, 3, 4, 5}, major=True),
    "griha_pravesh": Rule(_naks("Rohini", "Mrigashira", "Uttara Phalguni", "Chitra", "Anuradha", "Uttara Ashadha",
                                "Uttara Bhadrapada", "Revati"), {1, 3, 4, 5}, FIXED, major=True, avoid_chaturmas=True),
    "bhumi_puja": Rule(_naks("Rohini", "Mrigashira", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Anuradha",
                             "Uttara Ashadha", "Dhanishta", "Shatabhisha", "Uttara Bhadrapada", "Revati"),
                       {1, 3, 4, 5}, FIXED, major=True, avoid_chaturmas=True),
    "property_purchase": Rule(_naks("Mrigashira", "Punarvasu", "Ashlesha", "Magha", "Purva Phalguni", "Vishakha",
                                    "Anuradha", "Mula", "Purva Ashadha", "Purva Bhadrapada", "Revati"), {4, 5}, FIXED),
    "vehicle_purchase": Rule(_naks("Ashwini", "Rohini", "Punarvasu", "Pushya", "Hasta", "Chitra", "Swati", "Anuradha",
                                   "Shravana", "Dhanishta", "Shatabhisha", "Revati"), {0, 1, 3, 4, 5}, MOVABLE | DUAL),
    "business_start": Rule(_naks("Ashwini", "Rohini", "Mrigashira", "Punarvasu", "Pushya", "Uttara Phalguni", "Hasta",
                                 "Chitra", "Swati", "Anuradha", "Uttara Ashadha", "Shravana", "Uttara Bhadrapada",
                                 "Revati"), {1, 3, 4, 5}),
    "job_joining": Rule(_naks("Ashwini", "Rohini", "Mrigashira", "Pushya", "Uttara Phalguni", "Hasta", "Chitra",
                              "Anuradha", "Uttara Ashadha", "Uttara Bhadrapada", "Revati"), {0, 1, 3, 4, 5}),
    "travel": Rule(_naks("Ashwini", "Mrigashira", "Punarvasu", "Pushya", "Hasta", "Anuradha", "Shravana", "Dhanishta",
                         "Revati"), {0, 1, 2, 3, 4, 5, 6}, MOVABLE | DUAL, night=True),
    "naming": Rule(_naks("Ashwini", "Rohini", "Mrigashira", "Punarvasu", "Pushya", "Uttara Phalguni", "Hasta",
                         "Chitra", "Swati", "Anuradha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
                         "Uttara Bhadrapada", "Revati"), {1, 3, 4, 5}),
    "education_start": Rule(_naks("Ashwini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Hasta", "Chitra", "Swati",
                                  "Shravana", "Dhanishta", "Shatabhisha", "Revati"), {0, 3, 4, 5}, DUAL),
    "mundan": Rule(_naks("Ashwini", "Mrigashira", "Punarvasu", "Pushya", "Hasta", "Chitra", "Swati", "Jyeshtha",
                         "Shravana", "Dhanishta", "Shatabhisha", "Revati"), {1, 3, 4, 5}, major=True),
    "gold_purchase": Rule(_naks("Ashwini", "Rohini", "Mrigashira", "Punarvasu", "Pushya", "Uttara Phalguni", "Hasta",
                                "Chitra", "Swati", "Anuradha", "Uttara Ashadha", "Shravana", "Dhanishta",
                                "Uttara Bhadrapada", "Revati"), {0, 1, 3, 4, 5}),
    "general": Rule(_naks("Ashwini", "Rohini", "Mrigashira", "Punarvasu", "Pushya", "Uttara Phalguni", "Hasta",
                          "Chitra", "Swati", "Anuradha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
                          "Uttara Bhadrapada", "Revati"), {0, 1, 3, 4, 5}),
}
# Direction to avoid by weekday (Disha Shoola), Sunday first.
DISHA_SHOOLA = ["west", "east", "north", "north", "south", "west", "east"]
AVOIDED = "Rahu Kalam, Yamagandam, Gulika Kalam, Dur Muhurtam, Varjyam and Bhadra"


def day_blockers(rule: Rule, day: panchang.Day, direction: str = "") -> list[str]:
    """Reasons the whole day is unsuitable."""
    reasons = []
    if day.weekday not in rule.weekdays:
        reasons.append(f"{C.WEEKDAYS[day.weekday]} is not used for this activity")
    if direction and DISHA_SHOOLA[day.weekday] in direction.lower():
        reasons.append(f"Disha Shoola: avoid travelling {direction} on {C.WEEKDAYS[day.weekday]}")
    if rule.major:
        sun = eph.longitude("Sun", day.sunrise)
        for planet, limit in (("Jupiter", 11), ("Venus", 10)):
            if abs((eph.longitude(planet, day.sunrise) - sun + 180) % 360 - 180) < limit:
                reasons.append(f"{planet} is combust")
        if int(sun // 30) in (8, 11):
            reasons.append(f"Kharmas: the Sun is in {C.SIGNS[int(sun // 30)]}")
        if panchang.lunar_month(day.sunrise)["adhika"]:
            reasons.append("Adhika (extra) lunar month")
    if rule.avoid_chaturmas and _chaturmas(day.sunrise):
        reasons.append("Chaturmas")
    return reasons


def _chaturmas(jd: float) -> bool:
    month, tithi = panchang.lunar_month(jd)["index"], panchang.index_at("tithi", jd) + 1
    return (month == 3 and tithi >= 11) or month in (4, 5, 6) or (month == 7 and tithi < 11)


def _personal(people: dict[str, dict], nakshatra: int, moon_sign: int) -> tuple[bool, list[str]]:
    good, notes = True, []
    for name, chart in people.items():
        natal = chart["planets"]["Moon"]
        star, house = tara(natal["nakshatra_index"], nakshatra), house_from(moon_sign, natal["sign_index"])
        good = good and star["favourable"] and house not in (4, 8, 12)
        notes.append(f"{name}: {star['name']} tara, Moon in house {house} from the natal Moon")
    return good, notes


def windows_for_day(rule: Rule, day: panchang.Day, people: dict[str, dict]) -> list[dict]:
    bad, good = day.inauspicious(), day.auspicious()
    lagnas, choghadiya, limbs = day.lagnas(), day.choghadiya(), day.limbs
    close = day.next_sunrise if rule.night else day.sunset
    edges = {day.sunrise, close}
    for span in bad + good + choghadiya + [s for _, s in lagnas] + [s for v in limbs.values() for _, s in v]:
        edges |= {t for t in (span.start, span.end) if day.sunrise < t < close}
    # The Moon's sign can change inside a nakshatra, and chandra bala depends on it.
    moon_change = eph.next_multiple(panchang.moon, day.sunrise, 30, 2.6)
    edges |= {moon_change} if moon_change < close else set()
    edges, found = sorted(edges), []
    for start, end in zip(edges, edges[1:]):
        middle = (start + end) / 2
        inside = lambda spans: [s for s in spans if s.start <= middle < s.end]
        if inside(bad):
            continue
        index = {limb: next(i for i, s in spans if s.start <= middle < s.end) for limb, spans in limbs.items()}
        if index["tithi"] == 29 or index["tithi"] % 15 + 1 not in rule.tithis:
            continue
        if index["nakshatra"] not in rule.nakshatras or index["yoga"] in (16, 26):  # Vyatipata, Vaidhriti
            continue
        suits, notes = _personal(people, index["nakshatra"], int(panchang.moon(middle) // 30))
        if not suits:
            continue
        lagna = next(i for i, s in lagnas if s.start <= middle < s.end)
        chog = inside(choghadiya)[0].name
        extras = [s.name for s in inside(good)]
        score = 3 * (lagna in rule.lagnas) + 2 * (chog in panchang.GOOD_CHOGHADIYA) + 2 * len(extras)
        found.append({"start": start, "end": end, "score": score, "limbs": index, "lagna": lagna,
                      "lagna_preferred": lagna in rule.lagnas, "choghadiya": chog, "also": extras, "people": notes})
    return found


def search(activity: str, start: date, days: int, place: Place, people: dict[str, dict] | None = None,
           direction: str = "", minimum_minutes: int = 24, limit: int = 8, after: datetime | None = None) -> dict:
    """Best windows, highest score first. Reports why days were ruled out so an empty result is explainable."""
    if activity not in ACTIVITIES:
        raise ValueError(f"Unknown activity '{activity}'. Choose from: {', '.join(ACTIVITIES)}.")
    if not 1 <= days <= MAX_DAYS:
        raise ValueError(f"Search between 1 and {MAX_DAYS} days at a time.")
    rule, people, results, ruled_out = ACTIVITIES[activity], people or {}, [], {}
    earliest = eph.to_jd(after) if after else 0
    for offset in range(days):
        day = panchang.day(start + timedelta(days=offset), place)
        blockers = day_blockers(rule, day, direction)
        for reason in blockers:
            ruled_out[reason] = ruled_out.get(reason, 0) + 1
        if blockers:
            continue
        usable = 0
        for w in windows_for_day(rule, day, people):
            w["start"] = max(w["start"], earliest)
            if (w["end"] - w["start"]) * 1440 < minimum_minutes:
                continue
            usable += 1
            show = lambda jd: panchang.clock(jd, day.tz, day.date)
            results.append({
                "date": day.date.isoformat(), "weekday": C.WEEKDAYS[day.weekday], "start": show(w["start"]),
                "end": show(w["end"]), "minutes": round((w["end"] - w["start"]) * 1440), "score": w["score"],
                "tithi": panchang.tithi_name(w["limbs"]["tithi"]), "nakshatra": C.NAKSHATRAS[w["limbs"]["nakshatra"]],
                "yoga": C.YOGAS[w["limbs"]["yoga"]], "lagna": C.SIGNS[w["lagna"]],
                "lagna_preferred": w["lagna_preferred"], "choghadiya": w["choghadiya"], "also": w["also"],
                "people": w["people"]})
        if not usable:
            reason = "no window with a suitable tithi, nakshatra and yoga" + (" for these people" if people else "")
            ruled_out[reason] = ruled_out.get(reason, 0) + 1
    results.sort(key=lambda r: (-r["score"], r["date"], r["start"]))
    return {"activity": activity, "place": place.label, "time_zone": place.tz, "from": start.isoformat(),
            "days_searched": days, "windows": results[:limit], "windows_found": len(results),
            "days_ruled_out": ruled_out, "avoided": AVOIDED,
            "not_checked": "Navamsa and house strength of the muhurta lagna, eclipses, and regional or family customs. "
                           "A family priest should confirm the final time for a wedding or housewarming."}
