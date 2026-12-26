"""Panchang and kala timings for one civil date at one place."""
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

from . import constants as C
from . import ephemeris as eph
from .places import Place

NAK = 360 / 27
NUDGE = 1e-6  # days (0.09 s): steps past a boundary so the next span is the one that begins there

# Which eighth of the daytime (1-8), Sunday first.
RAHU = [8, 2, 7, 5, 6, 4, 3]
YAMA = [5, 4, 3, 2, 1, 7, 6]
GULIKA = [7, 6, 5, 4, 3, 2, 1]
# Which fifteenth of the day (or of the night, marked "n") is Dur Muhurtam, Sunday first.
DUR = [["d14"], ["d9", "d12"], ["d4", "n7"], ["d8"], ["d6", "d12"], ["d4", "d9"], ["d1", "d2"]]
# Start of Varjyam and Amrita Kala in sixtieths of each nakshatra's duration. Mula has two Varjyams.
VARJYAM = [(50,), (24,), (30,), (40,), (14,), (21,), (30,), (20,), (32,), (30,), (20,), (18,), (21,), (20,),
           (14,), (14,), (10,), (14,), (20, 56), (24,), (20,), (10,), (10,), (18,), (16,), (24,), (30,)]
AMRITA = [42, 48, 54, 52, 38, 35, 54, 44, 56, 54, 44, 42, 45, 44, 38, 38, 34, 38, 44, 48, 44, 34, 34, 42, 40, 48, 54]
_DAY_CHOGHADIYA = ["Udveg", "Char", "Labh", "Amrit", "Kaal", "Shubh", "Rog"]
_NIGHT_CHOGHADIYA = ["Shubh", "Amrit", "Char", "Rog", "Kaal", "Labh", "Udveg"]
_DAY_START = ["Udveg", "Amrit", "Rog", "Labh", "Shubh", "Char", "Kaal"]
_NIGHT_START = ["Shubh", "Char", "Kaal", "Udveg", "Amrit", "Rog", "Labh"]
GOOD_CHOGHADIYA = {"Amrit", "Shubh", "Labh", "Char"}
_HORA_ORDER = ["Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"]


@dataclass(frozen=True)
class Span:
    name: str
    start: float
    end: float

    def show(self, tz, base: date) -> dict:
        return {"name": self.name, "start": clock(self.start, tz, base), "end": clock(self.end, tz, base)}


def clock(jd: float, tz, base: date) -> str:
    """Local clock time, with the date added when it is not the panchang's own date."""
    local = eph.from_jd(jd + 30 / 86400, tz)
    return local.strftime("%H:%M" if local.date() == base else "%H:%M (%d %b)")


def moon(jd):
    return eph.longitude("Moon", jd)


def elongation(jd):
    return (eph.longitude("Moon", jd) - eph.longitude("Sun", jd)) % 360


def yoga_angle(jd):
    return (eph.longitude("Moon", jd) + eph.longitude("Sun", jd)) % 360


def tithi_name(index: int) -> str:
    """index 0-29, counted from Shukla Pratipada."""
    if index in (14, 29):
        return "Purnima" if index == 14 else "Amavasya"
    return ("Shukla " if index < 15 else "Krishna ") + C.TITHIS[index % 15]


def karana_name(index: int) -> str:
    """index 0-59 half-tithis, counted from Shukla Pratipada."""
    if index == 0:
        return "Kimstughna"
    return {57: "Shakuni", 58: "Chatushpada", 59: "Naga"}.get(index) or C.KARANAS[(index - 1) % 7]


LIMBS = {"tithi": (elongation, 12, 1.2, tithi_name), "nakshatra": (moon, NAK, 1.3, C.NAKSHATRAS.__getitem__),
         "yoga": (yoga_angle, NAK, 1.3, C.YOGAS.__getitem__), "karana": (elongation, 6, 0.7, karana_name)}


def index_at(limb: str, jd: float) -> int:
    angle, step, _, _ = LIMBS[limb]
    return int(angle(jd) // step)


def limb_spans(limb: str, start: float, end: float) -> list[tuple[int, Span]]:
    """Every tithi, nakshatra, yoga or karana that touches [start, end]."""
    angle, step, longest, name = LIMBS[limb]
    spans, at = [], start
    while at < end:
        index = int(angle(at + NUDGE) // step)
        finish = eph.next_multiple(angle, at + NUDGE, step, longest)
        spans.append((index, Span(name(index), at, finish)))
        at = finish
    return spans


def _new_moon_near(jd: float) -> float:
    for _ in range(6):
        jd -= ((elongation(jd) + 180) % 360 - 180) / 12.19
    return jd


def lunar_month(jd: float) -> dict:
    """Amanta lunar month; adhika when the Sun changes no sign between two new moons."""
    previous = _new_moon_near(jd - elongation(jd) / 12.19)
    following = _new_moon_near(previous + 29.53)
    first, second = (int(eph.longitude("Sun", t) // 30) for t in (previous, following))
    return {"index": (first + 1) % 12, "name": C.MONTHS[(first + 1) % 12], "adhika": first == second}


class Day:
    """All timings from one sunrise to the next. Times are Julian days (UT)."""

    def __init__(self, day: date, place: Place):
        self.date, self.place, self.tz = day, place, ZoneInfo(place.tz)
        midnight = eph.to_jd(datetime(day.year, day.month, day.day, tzinfo=self.tz))
        self.sunrise = eph.rise_or_set(midnight, place.lat, place.lon)
        self.sunset = eph.rise_or_set(self.sunrise, place.lat, place.lon, setting=True)
        self.next_sunrise = eph.rise_or_set(self.sunset, place.lat, place.lon)
        previous_sunset = eph.rise_or_set(self.sunrise - 1, place.lat, place.lon, setting=True)
        self.weekday = (day.weekday() + 1) % 7
        self.day_length = self.sunset - self.sunrise
        self.night_length = self.next_sunrise - self.sunset
        self._previous_night = self.sunrise - previous_sunset
        self.limbs = {limb: limb_spans(limb, self.sunrise, self.next_sunrise) for limb in LIMBS}

    def _part(self, name, number, of, night=False):
        start, length = (self.sunset, self.night_length) if night else (self.sunrise, self.day_length)
        return Span(name, start + length * (number - 1) / of, start + length * number / of)

    def _nakshatra_ghatis(self, name, offsets):
        spans = []
        for index, span in limb_spans("nakshatra", self.sunrise, self.next_sunrise):
            begin = _nakshatra_start(index, span.end)
            unit = (span.end - begin) / 60
            for offset in offsets[index] if isinstance(offsets[index], tuple) else (offsets[index],):
                part = Span(name, begin + offset * unit, begin + (offset + 4) * unit)
                if part.end > self.sunrise and part.start < self.next_sunrise:
                    spans.append(part)
        return spans

    def inauspicious(self) -> list[Span]:
        spans = [self._part("Rahu Kalam", RAHU[self.weekday], 8), self._part("Yamagandam", YAMA[self.weekday], 8),
                 self._part("Gulika Kalam", GULIKA[self.weekday], 8)]
        spans += [self._part("Dur Muhurtam", int(d[1:]), 15, night=d[0] == "n") for d in DUR[self.weekday]]
        spans += self._nakshatra_ghatis("Varjyam", VARJYAM)
        spans += [Span("Bhadra (Vishti)", s.start, min(s.end, self.next_sunrise))
                  for i, s in self.limbs["karana"] if karana_name(i).startswith("Vishti")]
        return sorted(spans, key=lambda s: s.start)

    def auspicious(self) -> list[Span]:
        muhurta = self._previous_night / 15
        spans = [Span("Brahma Muhurta", self.sunrise - 2 * muhurta, self.sunrise - muhurta)]
        if self.weekday != 3:  # Abhijit is not used on Wednesday
            spans.append(self._part("Abhijit Muhurta", 8, 15))
        spans += self._nakshatra_ghatis("Amrita Kala", AMRITA)
        return sorted(spans, key=lambda s: s.start)

    def choghadiya(self) -> list[Span]:
        spans = []
        for night, order, first in ((False, _DAY_CHOGHADIYA, _DAY_START), (True, _NIGHT_CHOGHADIYA, _NIGHT_START)):
            offset = order.index(first[self.weekday])
            spans += [self._part(order[(offset + i) % 7], i + 1, 8, night) for i in range(8)]
        return spans

    def horas(self) -> list[Span]:
        offset = _HORA_ORDER.index(C.WEEKDAY_LORDS[self.weekday])
        return [self._part(_HORA_ORDER[(offset + i) % 7], i % 12 + 1, 12, night=i >= 12) for i in range(24)]

    def lagnas(self) -> list[tuple[int, Span]]:
        spans, at = [], self.sunrise
        rising = lambda t: eph.lagna(t, self.place.lat, self.place.lon)
        while at < self.next_sunrise:
            sign = int(rising(at + NUDGE) // 30)
            finish = eph.next_multiple(rising, at + NUDGE, 30, 0.3)
            spans.append((sign, Span(C.SIGNS[sign], at, finish)))
            at = finish
        return spans

    def summary(self) -> dict:
        show = lambda spans: [s.show(self.tz, self.date) for s in spans]
        sun_sign, moon_sign = (int(eph.longitude(p, self.sunrise) // 30) for p in ("Sun", "Moon"))
        month = lunar_month(self.sunrise)
        return {
            "date": self.date.isoformat(), "place": self.place.label, "time_zone": self.place.tz,
            "weekday": C.WEEKDAYS[self.weekday],
            "lunar_month_amanta": ("Adhika " if month["adhika"] else "") + month["name"],
            "sunrise": clock(self.sunrise, self.tz, self.date), "sunset": clock(self.sunset, self.tz, self.date),
            "sun_sign": C.SIGNS[sun_sign], "moon_sign_at_sunrise": C.SIGNS[moon_sign],
            **{limb: [{"name": s.name, "until": clock(s.end, self.tz, self.date)} for _, s in spans]
               for limb, spans in self.limbs.items()},
            "auspicious": show(self.auspicious()), "inauspicious": show(self.inauspicious()),
            "choghadiya": show(self.choghadiya()), "hora": show(self.horas()),
        }


def _nakshatra_start(index: int, end: float) -> float:
    """When the Moon entered nakshatra `index`, given when it leaves."""
    low, high = end - 1.4, end - 0.7  # a nakshatra lasts about 0.88 to 1.12 days
    inside = lambda t: (moon(t) - index * NAK + 180) % 360 - 180 >= 0
    for _ in range(40):
        mid = (low + high) / 2
        low, high = (low, mid) if inside(mid) else (mid, high)
    return high


@lru_cache(maxsize=256)
def day(on: date, place: Place) -> Day:
    return Day(on, place)


def day_containing(moment: datetime, place: Place) -> Day:
    """The Hindu day (sunrise to sunrise) that contains an instant."""
    local = moment.astimezone(ZoneInfo(place.tz)).date()
    current = day(local, place)
    return current if eph.to_jd(moment) >= current.sunrise else day(local - timedelta(days=1), place)
