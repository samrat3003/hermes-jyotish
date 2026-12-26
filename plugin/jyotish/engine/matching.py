"""Ashtakoota (36 guna) matching, with Rajju, Vedha and Mangal dosha checks.

Schools differ on some Vashya, Yoni and Gana cells; the tables below follow one widely used version.
"""
from . import constants as C
from .chart import house_from

VARNA = [1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0]  # Brahmin 0 (highest) to Shudra 3
VARNA_NAMES = ["Brahmin", "Kshatriya", "Vaishya", "Shudra"]
VASHYA_NAMES = ["Chatushpada", "Manava", "Jalachara", "Vanachara", "Keeta"]
VASHYA = [[2, 1, 1, 0.5, 1], [1, 2, 0.5, 0, 1], [1, 0.5, 2, 1, 1], [0.5, 0, 1, 2, 0], [1, 1, 1, 0, 2]]
YONI_NAMES = ["Horse", "Elephant", "Sheep", "Serpent", "Dog", "Cat", "Rat", "Cow", "Buffalo", "Tiger", "Deer",
              "Monkey", "Mongoose", "Lion"]
YONI = [0, 1, 2, 3, 3, 4, 5, 2, 5, 6, 6, 7, 8, 9, 8, 9, 10, 10, 4, 11, 12, 11, 13, 0, 13, 7, 1]
YONI_POINTS = [[int(c) for c in row] for row in (
    "42232221013321", "24332222312320", "23421213312031", "33242111122202",
    "22124212210211", "22212402213321", "22111042222212", "12312224303221", "03312223412221", "11121120141121",
    "32220323214221", "33022322212432", "22301212222342", "10121121111224")]
GANA_NAMES = ["Deva", "Manushya", "Rakshasa"]
GANA = [0, 1, 2, 1, 0, 1, 0, 0, 2, 2, 1, 1, 0, 2, 0, 2, 0, 2, 2, 1, 1, 0, 2, 2, 1, 1, 0]
GANA_POINTS = [[6, 6, 1], [5, 6, 0], [0, 0, 6]]  # [groom][bride]
NADI_NAMES = ["Adi", "Madhya", "Antya"]
NADI = [[0, 1, 2, 2, 1, 0][n % 6] for n in range(27)]
RAJJU_NAMES = ["Pada", "Kati", "Nabhi", "Kantha", "Shira"]
RAJJU = [[0, 1, 2, 3, 4, 3, 2, 1, 0][n % 9] for n in range(27)]
VEDHA = [{0, 17}, {1, 16}, {2, 15}, {3, 14}, {5, 21}, {6, 20}, {7, 19}, {8, 18}, {9, 26}, {10, 25}, {11, 24},
         {12, 23}, {4, 13}, {13, 22}, {4, 22}]


def vashya_group(moon: dict) -> int:
    sign, degree = moon["sign_index"], moon["longitude"] % 30
    if sign == 8:
        return 1 if degree < 15 else 0
    if sign == 9:
        return 0 if degree < 15 else 2
    return {0: 0, 1: 0, 2: 1, 3: 2, 4: 3, 5: 1, 6: 1, 7: 4, 10: 1, 11: 2}[sign]


def maitri(a: str, b: str) -> float:
    if a == b:
        return 5
    regard = lambda x, y: 2 if y in C.FRIENDS[x] else 0 if y in C.ENEMIES[x] else 1
    return {(2, 2): 5, (1, 2): 4, (1, 1): 3, (0, 2): 1, (0, 1): 0.5, (0, 0): 0}[tuple(sorted((regard(a, b), regard(b, a))))]


def tara_points(groom: int, bride: int) -> float:
    return sum(1.5 for a, b in ((groom, bride), (bride, groom)) if ((b - a) % 27 % 9 + 1) not in C.BAD_TARAS)


def match(groom: dict, bride: dict) -> dict:
    """Compare two birth charts. The groom/bride order matters for Varna and Gana."""
    g, b = groom["planets"]["Moon"], bride["planets"]["Moon"]
    gs, bs, gn, bn = g["sign_index"], b["sign_index"], g["nakshatra_index"], b["nakshatra_index"]
    gl, bl = C.SIGN_LORDS[gs], C.SIGN_LORDS[bs]
    gv, bv = vashya_group(g), vashya_group(b)
    distance = house_from(bs, gs)
    bhakoot_ok = distance in (1, 3, 4, 7, 10, 11)
    row = lambda points, out_of, a, c: {"points": points, "out_of": out_of, "groom": a, "bride": c}
    kootas = {
        "Varna": row(int(VARNA[gs] <= VARNA[bs]), 1, VARNA_NAMES[VARNA[gs]], VARNA_NAMES[VARNA[bs]]),
        "Vashya": row(VASHYA[gv][bv], 2, VASHYA_NAMES[gv], VASHYA_NAMES[bv]),
        "Tara": row(tara_points(gn, bn), 3, g["nakshatra"], b["nakshatra"]),
        "Yoni": row(YONI_POINTS[YONI[gn]][YONI[bn]], 4, YONI_NAMES[YONI[gn]], YONI_NAMES[YONI[bn]]),
        "Graha Maitri": row(maitri(gl, bl), 5, gl, bl),
        "Gana": row(GANA_POINTS[GANA[gn]][GANA[bn]], 6, GANA_NAMES[GANA[gn]], GANA_NAMES[GANA[bn]]),
        "Bhakoot": row(7 if bhakoot_ok else 0, 7, C.SIGNS[gs], C.SIGNS[bs]),
        "Nadi": row(0 if NADI[gn] == NADI[bn] else 8, 8, NADI_NAMES[NADI[gn]], NADI_NAMES[NADI[bn]]),
    }
    notes = []
    if not bhakoot_ok and (gl == bl or maitri(gl, bl) >= 4):
        notes.append("Bhakoot dosha: the Moon-sign lords are the same or friendly, commonly treated as a cancellation.")
    if NADI[gn] == NADI[bn] and ((gn == bn and g["pada"] != b["pada"]) or (gn == bn) != (gs == bs)):
        notes.append("Nadi dosha: same nakshatra with different padas, or only one of rashi and nakshatra shared, "
                     "commonly treated as a cancellation.")
    gm, bm = groom["mangal_dosha"], bride["mangal_dosha"]
    if gm["present"] != bm["present"]:
        notes.append("Mangal dosha is present in only one chart.")
    for who, chart in (("groom", groom), ("bride", bride)):
        if not chart["time_known"]:
            notes.append(f"The {who}'s birth time is unknown, so this score is provisional. "
                         + " ".join(chart["warnings"][1:]))
    total = sum(k["points"] for k in kootas.values())
    return {"total": total, "out_of": 36,
            "traditional_reading": "below the usual minimum of 18" if total < 18 else
            "acceptable (18 to 24)" if total <= 24 else "good (above 24)" if total <= 32 else "excellent (above 32)",
            "kootas": kootas,
            "rajju": {"groom": RAJJU_NAMES[RAJJU[gn]], "bride": RAJJU_NAMES[RAJJU[bn]], "dosha": RAJJU[gn] == RAJJU[bn]},
            "vedha": {"dosha": {gn, bn} in VEDHA},
            "mangal_dosha": {"groom": gm, "bride": bm, "balanced": gm["present"] == bm["present"]}, "notes": notes}
