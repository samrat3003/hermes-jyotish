"""What named books say about planets in houses, reduced to topic signs and matched against a birth chart.

Each row is one planet. Its twelve cells are houses 1 to 12, separated by "|". "money+ siblings-" means the book
reads that placement as helping money and straining siblings. These are our own short codes, not the books' wording.

Left out on purpose: lifespan, death or widowhood, illness and deformity, sexual conduct and character judgements about
women, and everything about puberty. See docs/SOURCES.md.
"""
PHALADEEPIKA = {
    "Sun": "|education-|money+ general+ siblings-|home_property- career+ money- wellbeing-|money- children- education+|"
           "career+ money+ general+|marriage- career-|money-|spiritual+ children+|career+ money+ general+ children+ education+|"
           "money+ career+ wellbeing+|money- father- children-",
    "Moon": "|education+ money+|siblings+ general+|wellbeing+ home_property+ general+|children+ career+ education+|"
            "general- wellbeing-|marriage+|wellbeing-|money+ children+ spiritual+|career+ spiritual+ general+|"
            "money+ children+ general+|general- wellbeing-",
    "Mars": "|money- career-|general+ wellbeing+ siblings-|home_property- wellbeing-|children- education-|"
            "money+ career+ general+|marriage-|money-|general-|career+ general+|money+ general+ wellbeing+|marriage- general-",
    "Mercury": "education+ general+|money+ education+ career+|siblings+ general+ wellbeing-|"
               "education+ money+ home_property+ wellbeing+|education+ children+ wellbeing+|general-|education+ marriage+|"
               "career+ general+|education+ money+ spiritual+|career+ education+ wellbeing+|money+ general+ wellbeing+|"
               "money- education-",
    "Jupiter": "general+ wellbeing+ spiritual+|education+ money+|siblings+ general-|"
               "home_property+ mother+ children+ wellbeing+|children- education+ career+|education+ general-|"
               "marriage+ children+|money-|money+ children+ spiritual+ career+|career+ money+ general+|"
               "money+ general+ children-|children- general-",
    "Venus": "general+ wellbeing+|money+ education+|money- marriage- wellbeing-|home_property+ wellbeing+|"
             "money+ children+ education+ career+|money- wellbeing-|money+|money+ home_property+|"
             "career+ money+ marriage+ children+|career+ general+ wellbeing+|money+ wellbeing+|money+",
    "Saturn": "money- wellbeing-|money-|education+ general+ marriage+ wellbeing-|home_property- wellbeing-|"
              "children- education- money-|money+ career+|marriage- money-|money-|money- spiritual- children-|"
              "career+ general+|money+ wellbeing+|money- children-",
    "Rahu": "money+ general+|money+|money+ general+ siblings-|wellbeing-|children-|money+|marriage- money-|"
            "wellbeing- children-|career+ spiritual-|career+ general+|money+|money- spiritual-",
    "Ketu": "general- wellbeing-|education- money-|general+ marriage+ siblings-|"
            "home_property- wellbeing- foreign_travel+|children-|career+ general+ spiritual+|marriage-|career- general-|"
            "money- spiritual-|career- general+|money+ career+ general+ wellbeing+|money- spiritual-",
}
STRI_JATAKA = {
    "Sun": "wellbeing-|money- general-|wellbeing+|wellbeing-|children- general+ spiritual+|general+ money+|"
           "marriage- wellbeing-||money-|foreign_travel+ marriage-|money+ children+ general+|money- spiritual-",
    "Moon": "|money+ marriage+ spiritual+|wellbeing- general-|wellbeing+ spiritual+|children+ marriage+ wellbeing+|"
            "wellbeing- general-|marriage+ money+ general+|general-|spiritual+ children+ wellbeing+|"
            "general+ career+ spiritual+ money+|money+ general+ wellbeing+|money- general-",
    "Mars": "marriage- money-|money- marriage-|money+ siblings+ wellbeing+|home_property- wellbeing-|children-|"
            "marriage+ money+ wellbeing+ education+|marriage- money-|wellbeing- money-|money- spiritual-|"
            "general- spiritual-|money+ marriage+|money- wellbeing-",
    "Mercury": "marriage+ general+|money+ spiritual+|money+ children+ general+|wellbeing+ spiritual+|children- general-||"
               "general+ education+|wellbeing- general-|money+ spiritual+ general+|marriage+ money+ general+|"
               "money+ general+|general- wellbeing-",
    "Jupiter": "general+ wellbeing+|money+ marriage+|general- wellbeing-|wellbeing+ money+ home_property+|"
               "children+ spiritual+ general+|wellbeing-|marriage+ general+|wellbeing- home_property-|"
               "spiritual+ money+ general+|career+ general+|money+ general+|money- spiritual- wellbeing-",
    "Venus": "marriage+ money+|money+ general+|money- wellbeing-|money+ wellbeing+|money+ children+ general+|"
             "marriage- children-|marriage+ money+ education+|wellbeing- general-|money+ marriage+ spiritual+|"
             "money+ career+ general+|money+ home_property+ education+|money- wellbeing-",
    "Saturn": "wellbeing-|money- general-|general+ children+|wellbeing- general-|children-|children+ money+|"
              "marriage- wellbeing-|wellbeing-|general- education-|money-|children+ money+|wellbeing- general-",
}
RAHU_KETU_EXPERIENCE = {
    "Rahu": "general+ wellbeing+|money+|general+ education+ siblings-|home_property+ mother+|education-|career+|marriage+|"
            "money+|foreign_travel+ spiritual+|career+|general+|foreign_travel+ spiritual+ wellbeing-",
    "Ketu": "general+|money-|education+ siblings-|wellbeing- mother-|education- children-|career+ money+|marriage-||"
            "spiritual+|career-|siblings- general+|spiritual+ wellbeing-",
}
# Moon in 10 and Saturn in 4 are blank because the source used gives no reading for them.
CHAMATKAR_CHINTAMANI = {
    "Sun": "marriage- children- money-|education+ money-|siblings- general+ spiritual+|wellbeing- foreign_travel+|"
           "children- education+ money+|general+ money-|marriage- career- wellbeing-|wellbeing-|siblings- wellbeing-|"
           "career+ wellbeing-|money+ career+ children-|money+ general+",
    "Moon": "money- wellbeing-|money+ wellbeing+|money+ siblings+ spiritual+|career+ marriage+ children+|"
            "children+ money+ home_property+ spiritual+|general+ career- mother-|marriage+ money+|wellbeing-|general+||"
            "money+ career+ general+|wellbeing- money-",
    "Mars": "marriage- wellbeing-||money+ general+ siblings-|wellbeing- home_property+|children- wellbeing-|general+|"
            "foreign_travel+ marriage-|wellbeing- general-|money+|general+ career+|money- children-|spiritual-",
    "Mercury": "education+ career+|education+ general+|career+ siblings+|education+ career+ home_property-|children-|"
               "career+|marriage+ money+|money+ career+ general+|spiritual+ education+ general+|"
               "career+ money+ general+|money+|spiritual+",
    "Jupiter": "general+ spiritual+|education+ career+ money-|siblings+ money-|spiritual+ general+|education+ money+|"
               "marriage+ wellbeing- mother-|education+ general+|wellbeing- home_property-|"
               "home_property+ career+ spiritual+|home_property+ general+ children-|"
               "money+ education+ children+ father+|money-",
    "Venus": "wellbeing+ spiritual+ general+|education+ general+|children- marriage-|general+ mother+|"
             "children- education+|money- career-|children+ marriage+ general+|money-|"
             "money+ spiritual+ siblings+ wellbeing+|money+ spiritual+|money+ general+|money+ general-",
    "Saturn": "home_property+ money+ wellbeing-|money+ foreign_travel+|siblings-||children- education- money-|"
              "general+ money+|money+ marriage+ wellbeing-|money- wellbeing-|spiritual+|career-|money+ general+|"
              "foreign_travel+ general-",
    "Rahu": "general+|wellbeing-|general+|mother-|children+ marriage-|money+ general+|marriage-|home_property- career+|"
            "spiritual+ general+|money-|money+ children+|money- career-",
    "Ketu": "wellbeing-|money- career-|money+ general+|home_property- mother- wellbeing-|children-|general-|"
            "money- marriage-|money-|children- money+|wellbeing- father-|money+ education+ general+ children-|general+",
}
# Chamatkar Chintamani reverses some placements in certain signs (Aries = 0).
CHAMATKAR_BY_SIGN = {
    ("Moon", 1): ({0, 1, 3}, {"money": 1, "wellbeing": 1}), ("Rahu", 4): ({0, 3, 5}, {"mother": -1, "career": 1}),
    ("Ketu", 2): ({0, 2, 5}, {"wellbeing": 1}), ("Ketu", 7): ({7}, {"wellbeing": 1}),
    ("Ketu", 8): ({0, 5, 7}, {"money": 1}), ("Ketu", 10): ({0, 5, 7}, {"general": 1}),
}

# Lal Kitab is a view of its own: it ignores signs and judges strength by house number alone. Blank cells are
# placements it makes depend on other planets in ways these codes do not follow.
LAL_KITAB = {
    "Sun": "career+ money+ spiritual+|career+ siblings+|money+ siblings+ education+|money+ children+ career+|"
           "children+ career+|career+ marriage+ children-|career- marriage-|career+|money+ wellbeing+|career+ money+|"
           "career+ children+|wellbeing- career-",
    "Moon": "general+|education+ children+ home_property+ siblings+|money+|money+ education+ career+ wellbeing+|"
            "career+ children+|education-|money+ education+ career+|education- home_property-|"
            "spiritual+ children+ wellbeing+|money+ career+|children- career-|wellbeing- spiritual+",
    "Mars": "money+ career+ wellbeing-|money+ marriage+|siblings+ money+|marriage- wellbeing- money-|"
            "children+ money+ wellbeing-|career+ siblings-|money+ career+ marriage+|siblings-|"
            "career+ money+ siblings+|career+ money+ general+|money+ career+|money+ wellbeing+",
    "Mercury": "money+ career+ children+|money+|siblings+ money-|career+|money+|career+ home_property+|marriage+|"
               "money- career- wellbeing-|wellbeing- general-|career+ money+|children+ money- career-|"
               "wellbeing- money- children-",
    "Jupiter": "money+ wellbeing+|home_property+|education+ career+ money+|money+ home_property+ career+|"
               "children+ money+|spiritual+ money+|marriage+ children+ spiritual+|wellbeing+ spiritual+|"
               "money+ general+ children+|money- wellbeing- home_property-|marriage- money-|money+ wellbeing+",
    "Venus": "career+ marriage- spiritual-|money+ home_property+ children-|marriage+|money+ marriage-|"
             "career+ education+ marriage-|career-|marriage+ career+|marriage- money-|money-|career+ marriage+||"
             "marriage+ money+ spiritual+",
    "Saturn": "money-|money+ spiritual+|wellbeing+ money-||home_property- children-||career+ marriage+ money+|siblings-|"
              "career+ foreign_travel+ wellbeing+|career+ money+|children+|money+ home_property+",
    "Rahu": "career+ children-||money+ general+|||wellbeing+ general+||money- wellbeing-|siblings- children-||"
            "career- father-|wellbeing- money-",
    "Ketu": "|foreign_travel+|||money+ children+|general- wellbeing-|money+|marriage- wellbeing-|"
            "money+ foreign_travel+ children+||money+|money+ general+",
}
LAL_KITAB_STRONG = {"Sun": {1}, "Moon": {2}, "Mars": {10}, "Mercury": {6}, "Jupiter": {4}, "Venus": {12}, "Saturn": {7},
                    "Rahu": {3, 6}, "Ketu": {5, 9, 12}}
LAL_KITAB_WEAK = {"Sun": {7}, "Moon": {8}, "Mars": {4}, "Mercury": {12}, "Jupiter": {10}, "Venus": {6}, "Saturn": {1},
                  "Rahu": {8, 9, 11}, "Ketu": {6, 8}}

BOOKS = {"Phaladeepika": PHALADEEPIKA, "Chamatkar Chintamani": CHAMATKAR_CHINTAMANI,
         "Stri Jataka": STRI_JATAKA, "The Rahu Ketu Experience": RAHU_KETU_EXPERIENCE}
STRONG = {"exalted", "moolatrikona", "own sign"}
WORDS = {"home_property": "home and property", "foreign_travel": "foreign travel", "spiritual": "spiritual life",
         "general": "standing and character", "wellbeing": "general comfort"}


def effects(book: str | dict, planet: str, house: int) -> dict[str, int]:
    """Topic to +1 or -1 for one placement. `book` is a name in BOOKS or a table."""
    row = (BOOKS[book] if isinstance(book, str) else book).get(planet)
    if row is None:
        return {}
    return {word[:-1]: 1 if word[-1] == "+" else -1 for word in row.split("|")[house - 1].split()}


def _special(book: str, planet: str, row: dict, waxing: bool, found: dict) -> dict:
    """Placements whose result the book itself makes conditional."""
    if book == "Chamatkar Chintamani":
        signs, instead = CHAMATKAR_BY_SIGN.get((planet, row["house"]), (set(), found))
        return instead if row["sign_index"] in signs else found
    if book != "Phaladeepika" or row["house"] != 1:
        return found
    if planet == "Moon":
        sign = 1 if waxing else -1
        return {"general": sign, "money": sign, "wellbeing": sign}
    if planet == "Saturn" and row["dignity"] in STRONG:
        return {"career": 1, "general": 1}
    return found


def _join(names: list[str]) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def view(chart: dict, topic: str, gender: str | None = None) -> dict:
    """Every placement in the chart that a book links to the topic. The same reading in two books counts once."""
    planets = chart["planets"]
    waxing = (planets["Moon"]["longitude"] - planets["Sun"]["longitude"]) % 360 < 180
    books = [b for b in BOOKS if b != "Stri Jataka" or gender == "female"]
    readings = {}
    for planet, row in planets.items():
        for book in books:
            sign = _special(book, planet, row, waxing, effects(book, planet, row["house"])).get(topic)
            if sign:
                readings.setdefault((planet, sign), []).append(book)
    supports, challenges, softened = [], [], []
    for (planet, sign), sources in readings.items():
        row = planets[planet]
        fact = (f"{_join(sources)}: {planet} in house {row['house']} "
                f"{'helps' if sign > 0 else 'strains'} {WORDS.get(topic, topic)}")
        if sign < 0 and row["dignity"] in STRONG:
            softened.append(f"{fact}, softened because {planet} is strong ({row['dignity']})")
        elif sign > 0 and (row["dignity"] == "debilitated" or row["combust"]):
            softened.append(f"{fact}, weakened because {planet} is {'debilitated' if row['dignity'] == 'debilitated' else 'combust'}")
        else:
            (supports if sign > 0 else challenges).append(fact)
    disagree = [p for p in planets if (p, 1) in readings and (p, -1) in readings]
    return {"books_used": books, "supports": supports, "challenges": challenges, "softened": softened,
            "books_disagree_on": disagree}


def lal_kitab_view(chart: dict, topic: str) -> dict:
    """Lal Kitab's reading of the same houses, with its own idea of strong and weak houses."""
    supports, challenges = [], []
    for planet, row in chart["planets"].items():
        house = row["house"]
        sign = effects(LAL_KITAB, planet, house).get(topic)
        if sign:
            rank = " (its exalted house)" if house in LAL_KITAB_STRONG[planet] else \
                " (its debilitated house)" if house in LAL_KITAB_WEAK[planet] else ""
            (supports if sign > 0 else challenges).append(
                f"Lal Kitab: {planet} in house {house}{rank} {'helps' if sign > 0 else 'strains'} {WORDS.get(topic, topic)}")
    return {"supports": supports, "challenges": challenges}
