"""Evidence for one topic from separate views, and whether they agree.

Parashari judges the house, its lord and Vimshottari dasha, and the topic's divisional chart refines it. Jaimini judges
the chara karaka, arudha pada, rashi drishti and Chara dasha. A running mahadasha or antardasha that is linked to the
topic adds one fact each to its view, by the strength of its lord or, in Jaimini, the planets influencing its sign. The nakshatra view judges star lords and taras. Each view lists plain facts as supports or challenges.
The texts view matches named books' planet-in-house results, and Lal Kitab is kept apart because its rules differ.
The lean is a simple tally to keep answers consistent, not a classical strength calculation."""
from . import constants as C
from . import jaimini, texts, vargas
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
# The divisional chart that refines each topic, and the house read in it. Money uses D9, because D2 has no houses.
TOPIC_VARGA = {"general": ("D9", 1), "career": ("D10", 10), "money": ("D9", 2), "marriage": ("D9", 7),
               "children": ("D7", 5), "education": ("D24", 5), "home_property": ("D4", 4), "mother": ("D12", 4),
               "father": ("D12", 9), "siblings": ("D3", 3), "wellbeing": ("D9", 1), "foreign_travel": ("D9", 12),
               "spiritual": ("D9", 9)}
# How much each view counts in the consolidated answer. Our own choice, not a classical rule: change it here.
WEIGHTS = {"parashari": 28, "divisional": 12, "jaimini": 25, "texts": 15, "lal_kitab": 10, "nakshatra": 10}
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

    def judge_period(self, label, good, bad, why):
        """One fact for a running period, however many reasons it has, so that timing cannot swamp the birth chart."""
        if good != bad:
            (self.supports if good > bad else self.challenges).append(
                f"{label} is {'favourable' if good > bad else 'difficult'}: {why}")

    def judge_influence(self, planet, text, tolerant=False):
        if planet in BENEFICS:
            self.supports.append(text)
        elif planet in MALEFICS and not tolerant:
            self.challenges.append(text)

    def result(self) -> dict:
        balance = len(self.supports) - len(self.challenges)
        lean = "supportive" if balance >= 2 else "challenging" if balance <= -2 else "mixed"
        return {"lean": lean, "supports": self.supports, "challenges": self.challenges, "active_now": self.active_now}


def lord_strength(planets: dict, lord: str) -> tuple[int, int, str]:
    """Points for and against a dasha lord from sign, house and combustion. Nodes take the dignity of their sign's lord."""
    row, judged = planets[lord], View()
    if lord in ("Rahu", "Ketu"):
        ruler = C.SIGN_LORDS[row["sign_index"]]
        judged.judge_dignity(f"its sign lord {ruler}", planets[ruler])
    else:
        judged.judge_dignity("it", row)
    judged.judge_house("it", row["house"])
    return len(judged.supports), len(judged.challenges), ", ".join(judged.supports + judged.challenges)


def dasha_links(chart: dict, topic: str) -> dict[str, str]:
    """Which planets' periods bring this topic up, and why."""
    house, others, significators, _ = TOPICS[topic]
    planets, lagna = chart["planets"], chart["lagna"]["sign_index"]
    sign = (lagna + house - 1) % 12
    linked = {C.SIGN_LORDS[sign]: f"rules house {house}"}
    for planet, row in planets.items():
        if row["sign_index"] == sign:
            linked.setdefault(planet, f"sits in house {house}")
        elif aspects_sign(planet, row["sign_index"], sign):
            linked.setdefault(planet, f"aspects house {house}")
    for planet in significators:
        linked.setdefault(planet, f"is a natural significator of {topic}")
    for other in others:
        linked.setdefault(C.SIGN_LORDS[(lagna + other - 1) % 12], f"rules related house {other}")
    for node in ("Rahu", "Ketu"):  # a node also gives the results of the lord of its sign
        ruler = C.SIGN_LORDS[planets[node]["sign_index"]]
        if ruler in linked:
            linked.setdefault(node, f"acts for {ruler}, which {linked[ruler]}")
    return linked


def parashari(chart: dict, topic: str, dasha: dict | None) -> dict:
    house, _, significators, _ = TOPICS[topic]
    planets, lagna, view = chart["planets"], chart["lagna"]["sign_index"], View()
    sign = (lagna + house - 1) % 12
    lord = C.SIGN_LORDS[sign]
    view.judge_dignity(f"{lord}, lord of house {house},", planets[lord])
    view.judge_house(f"{lord}, lord of house {house},", planets[lord]["house"])
    growing = house in (3, 6, 10, 11)  # malefics do well in these houses
    for planet, row in planets.items():
        if row["sign_index"] == sign:
            view.judge_influence(planet, f"{planet} is in house {house}", growing)
        elif aspects_sign(planet, row["sign_index"], sign):
            view.judge_influence(planet, f"{planet} aspects house {house}", growing)
    for planet in significators:
        if planet in C.SEVEN:
            view.judge_dignity(f"{planet}, natural significator,", planets[planet])
    bindus = chart["ashtakavarga"]["Sarva"][sign]
    if bindus >= 30 or bindus <= 25:
        (view.supports if bindus >= 30 else view.challenges).append(f"house {house} has {bindus} sarvashtakavarga bindus")
    linked = dasha_links(chart, topic)
    for level in ("mahadasha", "antardasha", "pratyantardasha"):
        running = (dasha or {}).get(level)
        if not running or running["lord"] not in linked:
            continue
        lord_now = running["lord"]
        view.active_now.append(f"{lord_now} {level} until {running['end']}: {linked[lord_now]}")
        # A strong 6th or 8th lord is not plainly good for marriage or wellbeing, so that period is reported, not scored.
        unclear = topic != "career" and linked[lord_now].endswith(("related house 6", "related house 8"))
        if level != "pratyantardasha" and not unclear:
            view.judge_period(f"{lord_now}, {level} lord until {running['end']},", *lord_strength(planets, lord_now))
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
        active = False
        for name, target in targets.items():
            link = "holds" if running["sign_index"] == target else \
                "aspects" if target in jaimini.aspected_signs(running["sign_index"]) else ""
            if link:
                view.active_now.append(f"{running['sign']} Chara {level} until {running['end']}: {link} {name}")
                active = True
        if active:
            now = running["sign_index"]
            near = [p for p, row in planets.items()
                    if row["sign_index"] == now or now in jaimini.aspected_signs(row["sign_index"])]
            good, bad = ([p for p in near if p in group] for group in (BENEFICS, MALEFICS))
            why = "; ".join(f"{kind} {', '.join(found)} in or aspecting the sign"
                            for kind, found in (("benefics", good), ("malefics", bad)) if found)
            view.judge_period(f"{running['sign']} Chara {level} until {running['end']}", len(good), len(bad), why)
    return result | view.result()


def divisional_view(chart: dict, topic: str) -> dict:
    """How the topic's own divisional chart treats the birth-chart lord of the topic, and its own topic house."""
    code, house = TOPIC_VARGA[topic]
    full, view = vargas.varga(chart, code), View()
    lagna, planets = full["lagna_index"], full["planets"]
    natal_lord = C.SIGN_LORDS[(chart["lagna"]["sign_index"] + TOPICS[topic][0] - 1) % 12]
    varga_lord = C.SIGN_LORDS[(lagna + house - 1) % 12]
    labels = {natal_lord: f"{natal_lord}, birth-chart lord of the topic,"}
    labels.setdefault(varga_lord, f"{varga_lord}, lord of {code} house {house},")
    for planet, label in labels.items():
        view.judge_dignity(label, planets[planet] | {"combust": False})
        view.judge_house(f"{label} in {code}", planets[planet]["house"])
    for planet, row in planets.items():
        if row["house"] == house:
            view.judge_influence(planet, f"{planet} is in {code} house {house}", house in (3, 6, 10, 11))
    if natal_lord in vargas.vargottama(chart):
        view.supports.append(f"{natal_lord} is vargottama")
    result = {"chart": code, "name": full["name"], "house": house, "lagna": full["lagna"], **view.result()}
    del result["active_now"]
    if topic == "money":
        rows = vargas.varga(chart, "D2")["planets"]
        result["hora"] = {p: f"{rows[p]['hora_of']}'s hora" for p in dict.fromkeys((natal_lord, "Jupiter", "Venus"))}
    if "warning" in full:
        result["warning"] = full["warning"]
    return result


def texts_view(chart: dict, topic: str, gender: str | None) -> dict:
    found, view = texts.view(chart, topic, gender), View()
    view.supports, view.challenges = found["supports"], found["challenges"]
    result = found | view.result()
    del result["active_now"]
    return result


def lal_kitab_view(chart: dict, topic: str) -> dict:
    found, view = texts.lal_kitab_view(chart, topic), View()
    view.supports, view.challenges = found["supports"], found["challenges"]
    result = view.result()
    del result["active_now"]
    return result


def consolidate(views: dict) -> dict:
    """One weighted result. Each view gives a balance from -1 to +1; views with nothing to say are left out."""
    parts = {}
    for name, view in views.items():
        for_it, against = len(view["supports"]), len(view["challenges"])
        if for_it + against:
            parts[name] = (for_it - against) / (for_it + against + 1)  # the +1 keeps a single fact from being decisive
    total = sum(WEIGHTS[name] for name in parts)
    if not total:
        return {"lean": "mixed", "balance": 0, "firmness": "weak", "for": [], "against": [], "weights_percent": {}}
    balance = sum(WEIGHTS[name] * value for name, value in parts.items()) / total
    lean = "supportive" if balance >= 0.2 else "challenging" if balance <= -0.2 else "mixed"
    helping, opposing = ([n for n, v in parts.items() if way * v >= 0.2] for way in (1, -1))
    clash = helping and opposing
    firmness = "firm" if abs(balance) >= 0.4 and not clash and len(parts) > 1 else "moderate" if abs(balance) >= 0.2 else "weak"
    return {"lean": lean, "balance": round(balance, 2), "firmness": firmness, "for": helping, "against": opposing,
            "weights_percent": {name: round(100 * WEIGHTS[name] / total) for name in parts}}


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


def combine(chart: dict, topic: str, dasha: dict | None, chara: dict | None, transits: dict,
            gender: str | None = None) -> dict:
    if topic not in TOPICS:
        raise ValueError(f"Unknown topic '{topic}'. Choose from: {', '.join(TOPICS)}.")
    views = {}
    if chart["time_known"]:
        views = {"parashari": parashari(chart, topic, dasha), "divisional": divisional_view(chart, topic),
                 "jaimini": jaimini_view(chart, topic, chara), "texts": texts_view(chart, topic, gender),
                 "lal_kitab": lal_kitab_view(chart, topic)}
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
        varga, refined = views["divisional"], views["divisional"]["lean"]
        verb = "matches" if refined == first else "is mixed on" if refined == "mixed" else \
            "adds a clear lean to" if first == "mixed" else "goes against"
        agreement += f" {varga['chart']} {verb} the Parashari view ({refined})."
        if "warning" in varga:
            agreement += " Treat that as tentative: the birth time is close to a change of its lagna."
    return {"topic": topic, "consolidated": consolidate(views), "agreement": agreement, **views}
