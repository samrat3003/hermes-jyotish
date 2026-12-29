"""A month read through the person's own dasha dates, with an overall reading and the month's transits."""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from . import constants as C
from . import ephemeris as eph
from . import jaimini, synthesis, transits
from .chart import NAK, YEAR, dashas, divide, house_from, running_dasha
from .places import Place

LEVELS = ("mahadasha", "antardasha", "pratyantardasha", "sookshma dasha")
AREAS = ("career", "money", "marriage", "wellbeing")
MOST = 10  # periods listed for one month, so that short sub-periods do not turn into a list of hours


def windows(chart: dict, start: datetime, end: datetime) -> list[dict]:
    """The month cut at Vimshottari changes, at the finest level that still gives a readable number of periods."""
    rows = [{"lords": [p["lord"]], **p} for p in dashas(chart["planets"]["Moon"]["longitude"],
                                                        datetime.fromisoformat(chart["birth"]["utc"]))]
    inside = lambda found: [r for r in found if r["start"] < end and r["end"] > start]
    rows = inside(rows)
    for depth in range(1, len(LEVELS)):
        finer = inside([{**p, "lords": [*r["lords"], p["lord"]]} for r in rows for p in divide(r)])
        if depth > 2 and len(finer) > MOST:
            break
        rows = finer
    return [{"lords": r["lords"], "start": max(r["start"], start), "end": min(r["end"], end)} for r in rows]


def margin_days(chart: dict) -> float:
    """How far every Vimshottari date moves if the birth time is one minute out."""
    _, speed = eph.position("Moon", eph.to_jd(datetime.fromisoformat(chart["birth"]["utc"])))
    lord = C.DASHA_ORDER[int(chart["planets"]["Moon"]["longitude"] // NAK) % 9]
    return round(speed / 1440 / NAK * C.DASHA_YEARS[lord] * YEAR, 1)


def periods(chart: dict, start: datetime, end: datetime, now: datetime, topic: str, tz: ZoneInfo) -> list[dict]:
    topics = [t for t in (synthesis.TOPICS if topic == "general" else (topic,)) if t != "general"]
    links = {t: synthesis.dasha_links(chart, t) for t in topics}
    found = []
    for row in windows(chart, start, end):
        lord = row["lords"][-1]
        good, bad, why = synthesis.lord_strength(chart["planets"], lord)
        found.append({
            "start": f"{row['start'].astimezone(tz):%Y-%m-%d}", "end": f"{row['end'].astimezone(tz) - timedelta(seconds=1):%Y-%m-%d}",
            "now": row["start"] <= now < row["end"], "lord": lord, "level": LEVELS[len(row["lords"]) - 1],
            "within": " / ".join(row["lords"]), "tone": "favourable" if good > bad else "difficult" if bad > good else "mixed",
            "why": why or "neutral by sign and house", "touches": {t: links[t][lord] for t in topics if lord in links[t]}})
    return found


def dasha_changes(chart: dict, start: datetime, end: datetime, tz: ZoneInfo) -> list[dict]:
    """The larger changes inside the month, in both dasha systems."""
    rows, found = windows(chart, start, end), []
    for before, after in zip(rows, rows[1:]):
        level = next(i for i, pair in enumerate(zip(before["lords"], after["lords"])) if pair[0] != pair[1])
        if level < 3:
            found.append({"date": f"{after['start'].astimezone(tz):%Y-%m-%d}",
                          "change": f"{after['lords'][level]} {LEVELS[level]} begins"})
    step = jaimini.dasha_step(chart["lagna"]["sign_index"])
    for main in jaimini.chara_dashas(chart):
        for n, part in enumerate(jaimini.antardashas(main, step)):
            if start <= part["start"] < end:
                sign = C.SIGNS[part["sign"]]
                name = f"{C.SIGNS[main['sign']]} Chara mahadasha begins, with {sign} antardasha" if n == 0 else \
                    f"{sign} Chara antardasha begins"
                found.append({"date": f"{part['start'].astimezone(tz):%Y-%m-%d}", "change": name})
    return sorted(found, key=lambda r: r["date"])


def sign_changes(chart: dict, start: datetime, end: datetime, tz: ZoneInfo) -> list[dict]:
    moon, last, found = chart["planets"]["Moon"]["sign_index"], eph.to_jd(end), []
    lagna = chart["lagna"]["sign_index"] if chart["time_known"] else None
    for planet in C.PLANETS:
        if planet in ("Moon", "Ketu"):  # Ketu always moves with Rahu
            continue
        jd = eph.to_jd(start)
        while (move := transits.next_sign_change(planet, jd, 36)) and move["jd"] < last:
            jd, house = move["jd"], house_from(move["sign_index"], moon)
            row = {"date": f"{eph.from_jd(jd, tz):%Y-%m-%d}", "planet": planet, "to": move["to"], "house_from_moon": house,
                   "supportive_from_moon": house in C.GOCHARA_GOOD[planet]}
            if lagna is not None:
                row["house_from_lagna"] = house_from(move["sign_index"], lagna)
            found.append(row)
    return sorted(found, key=lambda r: r["date"])


def chandrashtama(chart: dict, start: datetime, end: datetime, tz: ZoneInfo) -> list[dict]:
    """When the Moon crosses the 8th sign from the natal Moon, traditionally kept for quieter work."""
    target, first, last = (chart["planets"]["Moon"]["sign_index"] + 7) % 12, eph.to_jd(start), eph.to_jd(end)
    within = lambda jd: int(eph.longitude("Moon", jd) // 30) == target
    steps = [first + n / 24 for n in range(int((last - first) * 24) + 1)]
    found, opened = [], None
    show = lambda jd: f"{eph.from_jd(jd, tz):%Y-%m-%d %H:00}"
    for jd in steps:
        if within(jd) and opened is None:
            opened = jd
        elif not within(jd) and opened is not None:
            found.append({"start": show(opened), "end": show(jd)})
            opened = None
    return found + ([{"start": show(opened), "end": show(last)}] if opened is not None else [])


def reading(chart: dict, first: date, place: Place, now: datetime, topic: str, gender: str | None) -> dict:
    """`first` is the first day of the month. The current month is read around today, any other around its 15th."""
    if topic not in synthesis.TOPICS:
        raise ValueError(f"Unknown topic '{topic}'. Choose from: {', '.join(synthesis.TOPICS)}.")
    tz = ZoneInfo(place.tz)
    start = datetime.combine(first, time(0), tz)
    after = (first + timedelta(days=32)).replace(day=1)
    end, current = datetime.combine(after, time(0), tz), start <= now < datetime.combine(after, time(0), tz)
    middle = now.astimezone(tz) if current else datetime.combine(first.replace(day=15), time(12), tz)
    sky = transits.transits(chart, eph.to_jd(middle))
    vim, chara = running_dasha(chart, middle), jaimini.running_chara_dasha(chart, middle) if chart["time_known"] else None
    combine = lambda t: synthesis.combine(chart, t, vim, chara, sky, gender)
    result = {"month": f"{first:%Y-%m}", "place": place.label, "time_zone": place.tz, "overall_for": f"{middle:%Y-%m-%d}"}
    if current:
        result["days_left"] = (after - middle.date()).days - 1
    result["overall"] = combine(topic)
    if topic == "general":
        result["areas"] = {}
        for area in AREAS:
            found = combine(area)
            active = [f for view in ("parashari", "jaimini") for f in found.get(view, {}).get("active_now", [])]
            result["areas"][area] = {**{k: found["consolidated"][k] for k in ("lean", "firmness")}, "active_now": active}
    if chart["time_known"]:
        result |= {"dasha": vim, "chara_dasha": chara, "periods": periods(chart, start, end, now, topic, tz),
                   "dasha_changes": dasha_changes(chart, start, end, tz),
                   "date_margin": f"Period dates move by about {margin_days(chart)} days for each minute the birth time is out."}
    else:
        result |= {"periods": [], "note": "Without a birth time there are no dasha dates, so the dates here come from transits only."}
    return result | {"transits": sky, "sign_changes": sign_changes(chart, start, end, tz),
                     "chandrashtama": chandrashtama(chart, start, end, tz),
                     "saturn": transits.sade_sati(int(eph.longitude("Saturn", eph.to_jd(middle)) // 30),
                                                  chart["planets"]["Moon"]["sign_index"])}


def as_text(name: str, found: dict) -> str:
    """The dates alone, for the /month command."""
    day = lambda text: f"{date.fromisoformat(text[:10]):%d %b}"
    lines = [f"{name}, {date.fromisoformat(found['month'] + '-01'):%B %Y}"]
    if found.get("note"):
        lines += ["", found["note"]]
    if found["periods"]:
        lines += ["", "Dasha periods"]
        lines += [f"• {day(p['start'])} to {day(p['end'])}: {p['within']}, {p['tone']}" + (" (now)" if p["now"] else "")
                  for p in found["periods"]]
        lines += ["", found["date_margin"]]
    if found.get("dasha_changes"):
        lines += ["", "Dasha changes"] + [f"• {day(c['date'])}: {c['change']}" for c in found["dasha_changes"]]
    lines += ["", "Planets changing sign"] + [f"• {day(m['date'])}: {m['planet']} to {m['to']}" for m in found["sign_changes"]]
    lines += ["", "Moon in the 8th from your birth Moon (keep it light)"]
    lines += [f"• {day(s['start'])} to {day(s['end'])}" for s in found["chandrashtama"]]
    return "\n".join(lines)
