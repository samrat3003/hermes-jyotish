"""Evidence for one topic from three separate views, and whether they agree.

Parashari judges the house, its lord and Vimshottari dasha. Jaimini judges the chara karaka, arudha pada, rashi drishti
and Chara dasha. The nakshatra view judges star lords and taras. Each view lists plain facts as supports or challenges.
The lean is a simple tally to keep answers consistent, not a classical strength calculation."""
from . import constants as C
from . import jaimini
from .chart import house_from
from .transits import tara

# topic: (main house, other houses, natural significators, chara karaka)
TOPICS = {
    "general": (1, (9, 10), ("Sun", "Moon"), "AK"), "career": (10, (6, 11), ("Sun", "Saturn", "Mercury"), "AmK"),
    "money": (2, (11,), ("Jupiter", "Venus"), "AmK"), "marriage": (7, (2, 8), ("Venus", "Jupiter"), "DK"),
    "children": (5, (9,), ("Jupiter",), "PK"), "education": (5, (4, 9), ("Mercury", "Jupiter"), "PK"),
    "home_property": (4, (11,), ("Mars", "Venus"), "MK"), "mother": (4, (), ("Moon",), "MK"),
    "father": (9, (), ("Sun",), None), "siblings": (3, (11,), ("Mars",), "BK"),
    "wellbeing": (1, (6, 8), ("Sun", "Moon"), "AK"), "foreign_travel": (12, (9, 3), ("Rahu", "Saturn"), None),
    "spiritual": (9, (5, 12), ("Jupiter", "Ketu"), "AK"),
}
BENEFICS, MALEFICS = {"Jupiter", "Venus", "Mercury"}, {"Saturn", "Mars", "Rahu", "Ketu"}
GRAHA_DRISHTI = {"Mars": (4, 7, 8), "Jupiter": (5, 7, 9), "Saturn": (3, 7, 10)}
STRONG = {"exalted", "moolatrikona", "own sign", "friendly sign"}
WEAK = {"debilitated", "enemy sign"}
# Stars counted from the birth star that nakshatra texts single out.
SPECIAL_STARS = {1: "Janma", 10: "Karma", 16: "Sanghatika", 18: "Samudayika", 19: "Adhana", 23: "Vainashika", 25: "Manasa"}


def aspects_sign(planet: str, at: int, sign: int) -> bool:
    """Parashari graha drishti. Rahu and Ketu are given no aspect, as schools disagree on theirs."""
    return planet not in ("Rahu", "Ketu") and house_from(sign, at) in GRAHA_DRISHTI.get(planet, (7,))


def star_lord(nakshatra: int) -> str:
    return C.DASHA_ORDER[nakshatra % 9]


class View:
    def __init__(self):
        self.supports, self.challenges, self.active_now = [], [], []

    def judge_dignity(self, label, row):
        if row["dignity"] in STRONG:
            self.supports.append(f"{label} is in its {row['dignity']}" if "sign" in row["dignity"] else f"{label} is {row['dignity']}")
        elif row["dignity"] in WEAK:
            self.challenges.append(f"{label} is debilitated" if row["dignity"] == "debilitated" else f"{label} is in an enemy sign")
        if row["combust"]:
            self.challenges.append(f"{label} is combust")

    def judge_house(self, label, house):
        if house in (1, 4, 5, 7, 9, 10, 11):
            self.supports.append(f"{label} is in house {house}")
        elif house in (6, 8, 12):
            self.challenges.append(f"{label} is in house {house}")

    def judge_influence(self, planet, text, tolerant=False):
        if planet in BENEFICS:
            self.supports.append(text)
        elif planet in MALEFICS and not tolerant:
            self.challenges.append(text)

    def result(self) -> dict:
        balance = len(self.supports) - len(self.challenges)
        lean = "supportive" if balance >= 2 else "challenging" if balance <= -2 else "mixed"
        return {"lean": lean, "supports": self.supports, "challenges": self.challenges, "active_now": self.active_now}


def parashari(chart: dict, topic: str, dasha: dict | None) -> dict:
    house, others, significators, _ = TOPICS[topic]
    planets, lagna, view = chart["planets"], chart["lagna"]["sign_index"], View()
    sign = (lagna + house - 1) % 12
    lord = C.SIGN_LORDS[sign]
    view.judge_dignity(f"{lord}, lord of house {house},", planets[lord])
    view.judge_house(f"{lord}, lord of house {house},", planets[lord]["house"])
    linked = {lord: f"rules house {house}"}
    growing = house in (3, 6, 10, 11)  # malefics do well in these houses
    for planet, row in planets.items():
        if row["sign_index"] == sign:
            view.judge_influence(planet, f"{planet} is in house {house}", growing)
            linked.setdefault(planet, f"sits in house {house}")
        elif aspects_sign(planet, row["sign_index"], sign):
            view.judge_influence(planet, f"{planet} aspects house {house}", growing)
            linked.setdefault(planet, f"aspects house {house}")
    for planet in significators:
        if planet in C.SEVEN:
            view.judge_dignity(f"{planet}, natural significator,", planets[planet])
        linked.setdefault(planet, f"is a natural significator of {topic}")
    for other in others:
        linked.setdefault(C.SIGN_LORDS[(lagna + other - 1) % 12], f"rules related house {other}")
    bindus = chart["ashtakavarga"]["Sarva"][sign]
    if bindus >= 30 or bindus <= 25:
        (view.supports if bindus >= 30 else view.challenges).append(f"house {house} has {bindus} sarvashtakavarga bindus")
    for level in ("mahadasha", "antardasha", "pratyantardasha"):
        running = (dasha or {}).get(level)
        if running and running["lord"] in linked:
            view.active_now.append(f"{running['lord']} {level} until {running['end']}: {linked[running['lord']]}")
    return {"house": house, "sign": C.SIGNS[sign], "lord": lord, **view.result()}


def jaimini_view(chart: dict, topic: str, chara: dict | None) -> dict:
    house, _, _, karaka = TOPICS[topic]
    planets, lagna, view = chart["planets"], chart["lagna"]["sign_index"], View()
    sign, spots = (lagna + house - 1) % 12, jaimini.padas(chart)
    pada = {1: "AL", 12: "UL"}.get(house, f"A{house}")
    targets = {f"house {house}": sign, f"{pada} ({C.SIGNS[spots[pada]]})": spots[pada]}
    if topic == "marriage":
        targets[f"UL ({C.SIGNS[spots['UL']]})"] = spots["UL"]
    result = {"pada": pada, "pada_sign": C.SIGNS[spots[pada]]}
    if karaka:
        planet = jaimini.karakas(chart)[karaka]
        label = f"{planet}, the {karaka},"
        view.judge_dignity(label, planets[planet])
        view.judge_house(label, planets[planet]["house"])
        targets[f"{karaka} {planet}"] = planets[planet]["sign_index"]
        result |= {"karaka": karaka, "karaka_planet": planet}
    if house != 1:
        view.judge_house(f"{pada}, counted from the Arudha Lagna,", house_from(spots[pada], spots["AL"]))
    for planet, row in planets.items():
        if sign in jaimini.aspected_signs(row["sign_index"]):
            view.judge_influence(planet, f"{planet} aspects house {house} by rashi drishti")
    for level in ("mahadasha", "antardasha"):
        running = (chara or {}).get(level)
        if not running:
            continue
        for name, target in targets.items():
            link = "holds" if running["sign_index"] == target else \
                "aspects" if target in jaimini.aspected_signs(running["sign_index"]) else ""
            if link:
                view.active_now.append(f"{running['sign']} Chara {level} until {running['end']}: {link} {name}")
    return result | view.result()


def nakshatra_view(chart: dict, topic: str, dasha: dict | None, transits: dict) -> dict:
    planets, view = chart["planets"], View()
    birth_star = planets["Moon"]["nakshatra_index"]
    result = {"birth_star": C.NAKSHATRAS[birth_star], "birth_star_lord": star_lord(birth_star)}

    def judge_tara(label, star):
        found = tara(birth_star, star)
        (view.supports if found["favourable"] else view.challenges).append(
            f"{label} is in {C.NAKSHATRAS[star]}, {found['name']} tara from the birth star")

    if chart["time_known"]:
        lagna, house = chart["lagna"]["sign_index"], TOPICS[topic][0]
        lord = C.SIGN_LORDS[(lagna + house - 1) % 12]
        star = planets[lord]["nakshatra_index"]
        ruler = star_lord(star)
        rules = [h for h in range(1, 13) if C.SIGN_LORDS[(lagna + h - 1) % 12] == ruler]
        result["topic_lord_star"] = {"planet": lord, "nakshatra": C.NAKSHATRAS[star], "star_lord": ruler,
                                     "star_lord_rules_houses": rules, "star_lord_in_house": planets[ruler]["house"]}
        view.judge_house(f"{ruler}, star lord of {lord} (lord of house {house}),", planets[ruler]["house"])
        for level in ("mahadasha", "antardasha"):
            if dasha:
                running = dasha[level]["lord"]
                judge_tara(f"Natal {running}, {level} lord,", planets[running]["nakshatra_index"])
    for planet in ("Jupiter", "Saturn", "Rahu"):
        star = C.NAKSHATRAS.index(transits[planet]["nakshatra"])
        judge_tara(f"Transiting {planet}", star)
        count = (star - birth_star) % 27 + 1
        if count in SPECIAL_STARS:
            view.active_now.append(f"Transiting {planet} is on the {SPECIAL_STARS[count]} star, number {count} from the birth star")
    return result | view.result()


def combine(chart: dict, topic: str, dasha: dict | None, chara: dict | None, transits: dict) -> dict:
    if topic not in TOPICS:
        raise ValueError(f"Unknown topic '{topic}'. Choose from: {', '.join(TOPICS)}.")
    views = {}
    if chart["time_known"]:
        views = {"parashari": parashari(chart, topic, dasha), "jaimini": jaimini_view(chart, topic, chara)}
    views["nakshatra"] = nakshatra_view(chart, topic, dasha, transits)
    if not chart["time_known"]:
        agreement = "Birth time unknown: only the nakshatra view is possible, and it is provisional."
    else:
        first, second = views["parashari"]["lean"], views["jaimini"]["lean"]
        if first == second:
            agreement = f"Parashari and Jaimini agree: {first}."
        elif {first, second} == {"supportive", "challenging"}:
            agreement = f"They disagree: Parashari is {first}, Jaimini is {second}. Say so plainly."
        else:
            agreement = f"Partial agreement: Parashari is {first}, Jaimini is {second}."
        timed = [name for name in ("parashari", "jaimini") if views[name]["active_now"]]
        agreement += {2: " Both dasha systems activate this topic now.", 0: " Neither dasha system activates it now."}.get(
            len(timed), f" Only the {timed[0].title() if timed else ''} dasha activates it now.")
    return {"topic": topic, **views, "agreement": agreement}
