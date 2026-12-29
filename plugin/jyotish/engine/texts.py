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
BOOKS = {"Phaladeepika": PHALADEEPIKA, "Stri Jataka": STRI_JATAKA, "The Rahu Ketu Experience": RAHU_KETU_EXPERIENCE}
STRONG = {"exalted", "moolatrikona", "own sign"}
WORDS = {"home_property": "home and property", "foreign_travel": "foreign travel", "spiritual": "spiritual life",
         "general": "standing and character", "wellbeing": "general comfort"}


def effects(book: str, planet: str, house: int) -> dict[str, int]:
    """Topic to +1 or -1 for one placement."""
    row = BOOKS[book].get(planet)
    if row is None:
        return {}
    return {word[:-1]: 1 if word[-1] == "+" else -1 for word in row.split("|")[house - 1].split()}


def _special(book: str, planet: str, row: dict, waxing: bool, found: dict) -> dict:
    """Placements whose result Phaladeepika makes conditional."""
    if book != "Phaladeepika" or row["house"] != 1:
        return found
    if planet == "Moon":
        sign = 1 if waxing else -1
        return {"general": sign, "money": sign, "wellbeing": sign}
    if planet == "Saturn" and row["dignity"] in STRONG:
        return {"career": 1, "general": 1}
    return found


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
        fact = (f"{' and '.join(sources)}: {planet} in house {row['house']} "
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
