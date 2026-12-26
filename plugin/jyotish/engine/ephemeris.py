"""Thin wrapper over Swiss Ephemeris: sidereal (Lahiri) positions, lagna, sunrise and root finding.

Uses the built-in Moshier model, so no data files are needed. Rahu/Ketu are the mean nodes.
Swiss Ephemeris keeps global state, so every call goes through one lock.
"""
import threading
from datetime import datetime, timedelta, timezone

import swisseph as swe

_LOCK = threading.RLock()
_IDS = {"Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS, "Mercury": swe.MERCURY, "Jupiter": swe.JUPITER,
        "Venus": swe.VENUS, "Saturn": swe.SATURN, "Rahu": swe.MEAN_NODE}
_FLAGS = swe.FLG_MOSEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def to_jd(moment: datetime) -> float:
    if moment.tzinfo is None:
        raise ValueError("a time zone is required")
    return (moment - _EPOCH).total_seconds() / 86400 + 2440587.5


def from_jd(jd: float, tz=timezone.utc) -> datetime:
    return (_EPOCH + timedelta(seconds=round((jd - 2440587.5) * 86400))).astimezone(tz)


def position(planet: str, jd: float) -> tuple[float, float]:
    """Sidereal longitude and daily speed, in degrees."""
    if planet == "Ketu":
        lon, speed = position("Rahu", jd)
        return (lon + 180) % 360, speed
    with _LOCK:
        swe.set_sid_mode(swe.SIDM_LAHIRI)
        values, _ = swe.calc_ut(jd, _IDS[planet], _FLAGS)
    return values[0] % 360, values[3]


def longitude(planet: str, jd: float) -> float:
    return position(planet, jd)[0]


def ayanamsa(jd: float) -> float:
    with _LOCK:
        swe.set_sid_mode(swe.SIDM_LAHIRI)
        return swe.get_ayanamsa_ex_ut(jd, swe.FLG_MOSEPH)[1]


def lagna(jd: float, lat: float, lon: float) -> float:
    with _LOCK:
        swe.set_sid_mode(swe.SIDM_LAHIRI)
        return swe.houses_ex(jd, lat, lon, b"W", swe.FLG_SIDEREAL)[1][0] % 360


def rise_or_set(jd_start: float, lat: float, lon: float, setting: bool = False) -> float:
    """Next sunrise (or sunset) after jd_start: upper limb, with refraction."""
    event = swe.CALC_SET if setting else swe.CALC_RISE
    with _LOCK:
        status, times = swe.rise_trans(jd_start, swe.SUN, event, (lon, lat, 0), 1013.25, 15, swe.FLG_MOSEPH)
    if status != 0:
        raise ValueError("The Sun does not rise and set at this latitude on this date, "
                         "so sunrise-based timings cannot be calculated.")
    return times[0]


def next_multiple(angle, jd: float, step: float, max_days: float) -> float:
    """First time after jd when angle(jd), an increasing angle in degrees, reaches the next multiple of step."""
    target = (int(angle(jd) // step) + 1) * step

    def remaining(t):  # signed distance to the target in (-180, 180]
        return (target - angle(t) + 180) % 360 - 180

    low, high = jd, jd
    stride = max_days / 8
    while remaining(high) > 0:
        low, high = high, high + stride
        if high > jd + max_days * 2:
            raise ArithmeticError("boundary not found")
    for _ in range(40):
        mid = (low + high) / 2
        low, high = (mid, high) if remaining(mid) > 0 else (low, mid)
    return high
