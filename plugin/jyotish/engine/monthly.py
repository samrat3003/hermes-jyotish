"""A month read through the person's own dasha dates, with an overall reading and the month's transits."""
import calendar
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from . import constants as C
from . import ephemeris as eph
from . import dasha_texts, jaimini, synthesis, transits
from .chart import NAK, YEAR, dashas, divide, house_from, running_dasha
from .places import Place

LEVELS = ("mahadasha", "antardasha", "pratyantardasha", "sookshma dasha")
NO_TIME = "Without a birth time there are no dasha dates, so the dates here come from transits only."
AREAS = ("career", "money", "marriage", "wellbeing")
LONG = 30  # days; around today, a pratyantardasha longer than this is also cut at its sookshma dashas
MOST = 10  # periods listed for one month, so that short sub-periods do not turn into a list of hours


def windows(chart: dict, start: datetime, end: datetime, depth: int | None = None) -> list[dict]:
    """A span cut at Vimshottari changes: to `depth` levels, or the finest giving a readable number of periods."""
    rows = [{"lords": [p["lord"]], **p} for p in dashas(chart["planets"]["Moon"]["longitude"],
                                                        datetime.fromisoformat(chart["birth"]["utc"]))]
    inside = lambda found: [r for r in found if r["start"] < end and r["end"] > start]
    rows = inside(rows)
    for level in range(1, depth or len(LEVELS)):
        finer = inside([{**p, "lords": [*r["lords"], p["lord"]]} for r in rows for p in divide(r)])
        if depth is None and level > 2 and len(finer) > MOST:
            break
        rows = finer
    return [{"lords": r["lords"], "start": max(r["start"], start), "end": min(r["end"], end),
             "full": (r["start"], r["end"])} for r in rows]


def shift(on: date, months: int) -> date:
    """The same day in another month, or that month's last day if it is shorter."""
    index = on.year * 12 + on.month - 1 + months
    year, month = divmod(index, 12)
    return date(year, month + 1, min(on.day, calendar.monthrange(year, month + 1)[1]))


def margin_days(chart: dict) -> float:
    """How far every Vimshottari date moves if the birth time is one minute out."""
    _, speed = eph.position("Moon", eph.to_jd(datetime.fromisoformat(chart["birth"]["utc"])))
    lord = C.DASHA_ORDER[int(chart["planets"]["Moon"]["longitude"] // NAK) % 9]
    return round(speed / 1440 / NAK * C.DASHA_YEARS[lord] * YEAR, 1)


def margin_text(chart: dict) -> str:
    return f"Period dates move by about {margin_days(chart)} days for each minute the birth time is out."


TONES = {1: "favourable", 0: "mixed", -1: "difficult"}
sign_of = lambda n: (n > 0) - (n < 0)


def detail(chart: dict, row: dict, links: dict) -> dict:
    """What one period's lord does in this chart, and what Parashara says of the period."""
    lord, main, planets = row["lords"][-1], row["lords"][-2], chart["planets"]
    good, bad, why = synthesis.lord_strength(planets, lord)
    said = dasha_texts.result(*dasha_texts.cell(
        dasha_texts.PRATYANTAR if len(row["lords"]) == 3 else dasha_texts.SOOKSHMA, main, lord))
    judged = sign_of(good - bad)
    return {"lord": lord, "tone": TONES[sign_of(judged + dasha_texts.lean(said))], "chart_tone": TONES[judged],
            "why": why or "neutral by sign and house", "parashara": said,
            "touches": {t: found[lord] for t, found in links.items() if lord in found}}


def lord_transit(chart: dict, lord: str, row: dict) -> dict:
    """Where the period's lord is travelling halfway through it."""
    sign = int(eph.longitude(lord, eph.to_jd(row["start"] + (row["end"] - row["start"]) / 2)) // 30)
    from_moon = house_from(sign, chart["planets"]["Moon"]["sign_index"])
    at = house_from(sign, chart["lagna"]["sign_index"])
    found = {"sign": C.SIGNS[sign], "house_from_lagna": at, "about": dasha_texts.HOUSES[at],
             "house_from_moon": from_moon, "supportive_from_moon": from_moon in C.GOCHARA_GOOD[lord]}
    return found | ({"ashtakavarga_bindus": chart["ashtakavarga"][lord][sign]} if lord in C.SEVEN else {})


def setting(chart: dict, start: datetime, end: datetime, tz: ZoneInfo) -> list[dict]:
    """The mahadasha and antardasha behind the shorter periods, with what Parashara says of them."""
    planets, found = chart["planets"], []
    for depth, level in ((1, "mahadasha"), (2, "antardasha")):
        for row in windows(chart, start, end, depth=depth):
            main, lord = row["lords"][0], row["lords"][-1]
            cell = dasha_texts.split(dasha_texts.MAHA[lord]) if depth == 1 else dasha_texts.cell(dasha_texts.ANTAR, main, lord)
            side, why = dasha_texts.placement(planets, lord, main, synthesis.lord_strength(planets, lord))
            phase = dasha_texts.MAHA_PHASE.get(lord) if depth == 1 else dasha_texts.ANTAR_PHASE.get((main, lord))
            found.append({"level": level, "lords": " / ".join(row["lords"]), "since": f"{row['full'][0].astimezone(tz):%Y-%m-%d}",
                          "until": f"{row['full'][1].astimezone(tz):%Y-%m-%d}", **dasha_texts.result(*cell), "applies": side,
                          "why": why, "activates": dasha_texts.activates(chart, lord), **({"phase": phase} if phase else {})})
    return found


def topic_links(chart: dict, topic: str) -> dict:
    return {t: synthesis.dasha_links(chart, t) for t in (synthesis.TOPICS if topic == "general" else (topic,)) if t != "general"}


def periods(chart: dict, start: datetime, end: datetime, now: datetime, topic: str, tz: ZoneInfo) -> list[dict]:
    links = topic_links(chart, topic)
    return [{"start": f"{row['start'].astimezone(tz):%Y-%m-%d}",
             "end": f"{row['end'].astimezone(tz) - timedelta(seconds=1):%Y-%m-%d}", "now": row["start"] <= now < row["end"],
             "level": LEVELS[len(row["lords"]) - 1], "within": " / ".join(row["lords"]), **detail(chart, row, links),
             "activates": dasha_texts.activates(chart, row["lords"][-1])} for row in windows(chart, start, end)]


def around(chart: dict, today: date, place: Place, now: datetime, topic: str, gender: str | None) -> dict:
    """One month either side of today, cut at pratyantardasha dates, with everything filed under its period.

    Two antardashas either side always reach further than this, since the shortest lasts over three months."""
    tz = ZoneInfo(place.tz)
    first, last = max(shift(today, -1), date.fromisoformat(chart["birth"]["date"])), shift(today, 1)
    start, end = (datetime.combine(d, time(0), tz) for d in (first, last + timedelta(days=1)))
    sky = transits.transits(chart, eph.to_jd(now))
    vim, chara = running_dasha(chart, now), jaimini.running_chara_dasha(chart, now) if chart["time_known"] else None
    background = {}
    for name in (("general", *AREAS) if topic == "general" else (topic,)):
        found = synthesis.combine(chart, name, vim, chara, sky, gender)["consolidated"]
        background[name] = {k: found[k] for k in ("lean", "firmness")}
    moves, quiet = sign_changes(chart, start, end, tz), chandrashtama(chart, start, end, tz)
    result = {"from": first.isoformat(), "today": today.isoformat(), "to": last.isoformat(), "place": place.label,
              "time_zone": place.tz, "background": background,
              "saturn": transits.sade_sati(int(eph.longitude("Saturn", eph.to_jd(now)) // 30),
                                           chart["planets"]["Moon"]["sign_index"])}
    if not chart["time_known"]:
        return result | {"periods": [], "note": NO_TIME, "sign_changes": moves, "chandrashtama": quiet}

    links = topic_links(chart, topic)
    day = lambda moment: f"{moment.astimezone(tz):%Y-%m-%d}"

    def describe(row):
        return {"start": day(row["start"]), "end": min(day(row["end"]), last.isoformat()),
                "when": "now" if row["start"] <= now < row["end"] else "past" if row["end"] <= now else "coming",
                **detail(chart, row, links)}

    rows = []
    for row in windows(chart, start, end, depth=3):
        shown = describe(row)
        shown |= {"activates": dasha_texts.activates(chart, shown["lord"]), "lord_transit": lord_transit(chart, shown["lord"], row),
                  "within": " / ".join(row["lords"]), "runs_from": day(row["full"][0]), "runs_to": day(row["full"][1]),
                  "sign_changes": [m for m in moves if day(row["start"]) <= m["date"] and
                                   (m["date"] < day(row["end"]) or row["end"] == end)],
                  "quiet_days": [q for q in quiet if row["start"] <= datetime.strptime(q["start"], "%Y-%m-%d %H:%M")
                                 .replace(tzinfo=tz) < row["end"]]}
        if (row["end"] - row["start"]).days > LONG:
            shown["parts"] = [describe(part) for part in windows(chart, row["start"], row["end"], depth=4)]
        rows.append(shown)
    return result | {"setting": setting(chart, start, end, tz), "periods": rows, "date_margin": margin_text(chart),
                     "dasha_changes": dasha_changes(chart, start, end, tz)}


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
    """Every planet but the Moon changing sign in the span."""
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
        result |= {"dasha": vim, "chara_dasha": chara, "setting": setting(chart, start, end, tz), "periods": periods(chart, start, end, now, topic, tz),
                   "dasha_changes": dasha_changes(chart, start, end, tz),
                   "date_margin": margin_text(chart)}
    else:
        result |= {"periods": [], "note": NO_TIME}
    return result | {"transits": sky, "sign_changes": sign_changes(chart, start, end, tz),
                     "chandrashtama": chandrashtama(chart, start, end, tz),
                     "saturn": transits.sade_sati(int(eph.longitude("Saturn", eph.to_jd(middle)) // 30),
                                                  chart["planets"]["Moon"]["sign_index"])}


def as_text(name: str, found: dict) -> str:
    """The dates alone, for the /month command."""
    day = lambda text: f"{date.fromisoformat(text[:10]):%d %b}"
    if "month" not in found:
        return around_text(name, found, day)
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


def around_text(name: str, found: dict, day) -> str:
    full = lambda text: f"{date.fromisoformat(text):%d %b %Y}"
    lines = [f"{name}, {full(found['from'])} to {full(found['to'])}"]
    span = lambda p: f"{day(p['start'])} to {day(p['end'])}"
    mark = lambda p: " (now)" if p["when"] == "now" else ""
    move = lambda m: f"• {day(m['date'])}: {m['planet']} enters {m['to']}"
    rest = lambda q: f"• {day(q['start'])} to {day(q['end'])}: Moon in the 8th, keep it light"
    for p in found["periods"]:
        lines += ["", f"{span(p)}: {p['within']}, {p['tone']}{mark(p)}"]
        lines += [f"• {span(part)}: {part['lord']}, {part['tone']}{mark(part)}" for part in p.get("parts", [])]
        lines += [move(m) for m in p["sign_changes"]] + [rest(q) for q in p["quiet_days"]]
    if found.get("note"):
        lines += ["", found["note"], ""] + [move(m) for m in found["sign_changes"]] + [rest(q) for q in found["chandrashtama"]]
    return "\n".join(lines + (["", found["date_margin"]] if found.get("date_margin") else []))
