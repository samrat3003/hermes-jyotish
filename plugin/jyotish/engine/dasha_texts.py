"""What Brihat Parashara Hora Shastra says about dasha periods, as short modern phrases of our own.

Every row belongs to the longer period's lord. Its nine cells are the sub-period lords in dasha order, starting from the
row's own lord and separated by "|". Within a cell, results before ">" help and those after it strain. "Royal favour"
becomes support from people in authority, "enemies" becomes rivals, and horses or elephants become vehicles.

ANTAR comes from chapters 52 to 60. There Parashara gives good and bad results according to how the sub-period lord is
placed. PRATYANTAR (chapter 61) and SOOKSHMA (chapter 62) are given without conditions.

Left out on purpose: death, lifespan, named diseases, bereavement and results that rest on caste. See docs/SOURCES.md.
"""
from . import constants as C
from .chart import house_from

BOOK = "Brihat Parashara Hora Shastra"

# Chapter 47: the mahadasha itself.
MAHA = {
    "Sun": "honour, money and support from people in authority > money loss, displeasure of authority, a dent in reputation",
    "Moon": "comfort, good fortune, growth in family and property > low energy, mental strain, trouble with staff, property loss",
    "Mars": "status, land and money, rivals beaten through courage > wishes blocked and effort without the hoped-for result",
    "Rahu": "support from authority, wider influence, vehicles, foreign travel > loss of position, mental strain",
    "Jupiter": "standing, honour, courage, learning and worship > loss of position, mental strain, worry about children",
    "Saturn": "honour, reputation, money, success in study > loss of position, fear, distance from parents, restrictions",
    "Mercury": "happiness, money, reputation, knowledge, support from authority > disputes with relatives, dependence on others, "
               "moves away from home",
    "Ketu": "support from authority, wider influence, vehicles, travel > tiring journeys, loss of position, unsettled mind",
    "Venus": "vehicles, clothes, valuables, celebrations at home, charitable works > falling business profit, quarrels with relatives",
}
MAHA_PHASE = {"Mars": "easier at the start and harder towards the end", "Jupiter": "difficult at first, then happy and respected",
              "Mercury": "money and learning early, honour in the middle, harder at the end",
              "Ketu": "strong at the start, anxious in the middle"}

ANTAR = {
    "Sun": "money and good harvests from work > the reverse: money and standing slip|"
           "marriage or happiness with a partner, celebrations, property, support from authority > public disputes, friction with "
           "government, money loss, mental strain|"
           "land, money, support from authority, leadership, a firm mind > harsh temper, money lost through authority, conflict with "
           "siblings, career setback|"
           "good energy, contentment, recognition and fortune > loss of position or money, theft, tension at home|"
           "marriage or a child in the family, meeting influential people, aims fulfilled, money > |"
           "rivals beaten, ceremonies at home, respect, modest gains > work or money loss, sudden quarrels with relatives|"
           "status, enthusiasm, family happiness, vehicles, rising profit, pilgrimage > |"
           "past good work bears fruit, family happiness, good name > expenses, mental strain, displeasure of authority, loss of "
           "position or friends|"
           "enjoyment, money, journeys, prosperity at home, valuables, reputation > displeasure of authority, mental strain, worry "
           "about family or money",
    "Moon": "strength, leadership, happiness > money loss, demotion, mental strain, conflict with authority|"
            "good fortune, respect, clothes and ornaments, success > quarrels, harsh words, loss of home or land, low energy|"
            "small gains at the beginning > trouble from rivals or authority, loss of friends or respect, mental strain|"
            "high position, support from authority, money, celebrations > loss of position, sudden quarrels, worry about children or teachers|"
            "friends, money, business gains, growth at home, help from staff > |"
            "money, support from authority, learning, good company > loss of land, tension in the family, low energy|"
            "money, happiness with children and partner > money loss, plans failing through rivals, sudden quarrels|"
            "high position, vehicles, a new home, land, good food, money > loss of land, distance from friends, opposition from authority|"
            "lost money or position recovered, a happy home, land through a well-placed friend > trouble from authority, theft, tiring travel",
    "Mars": "support from authority, prosperity > losses, fear, injury risk|"
            "recognition, property, marriage, gains > theft, injury risk, money loss|"
            "reputation, recognition, growth at home, good health > trouble from authority or theft, distance from siblings|"
            "support from government, good name, growth > trouble from authority, loss of money or land, restrictions|"
            "right conduct, good name, vehicles, work with authority, success on the land > loss of respect, restrictions, family and money "
            "losses, quarrels|"
            "support from authority, peace, money, land, good name > quarrels, theft, tension in the family|"
            "status, happiness, vehicles > loss of respect, mental strain, money loss|"
            "vehicles, reputation, prosperity, happiness through children > failed work, mental and physical strain, fear|"
            "wide influence, comforts, good works, marriage celebrations, happiness > loss of land, theft, weakness",
    "Rahu": "position, support from authority, money, family growth, happiness > theft, injury risk, long strain|"
            "status, courage, rivals beaten, support from authority, growth of property > money loss, obstacles, loss of respect|"
            "work for people in authority, honour, celebrations, merit > trouble from powerful people, business quarrels, tension at home|"
            "money through business, knowledge, good vehicles, health, enthusiasm > poor judgement, dishonesty around you, theft, loss of comfort|"
            "money, comfort, honour > aimless wandering, theft, mental strain, low energy|"
            "prosperity, honour, more influence, marriage or celebrations > sudden quarrels, family separation, low energy|"
            "support from authority, money, good name, running an organisation or community, foreign travel > conflict with government, more "
            "rivals, loss of property or money|"
            "respect, money, good health, ornaments, vehicles, growth of property > loss of property or money, danger on the road|"
            "lost money or position recovered, property growth, travel, meeting influential people, enthusiasm > loss of position, family "
            "discord, theft",
    "Jupiter": "money, vehicles, respect from people in authority > poor company, quarrels with relatives, money loss|"
               "position, money, land, vehicles, travel towards the west, children's progress > mental strain, money loss, trouble at home, "
               "distance from relatives|"
               "money, support from authority, happy parents, happiness with a partner > business setbacks, money loss, theft, sudden "
               "quarrels at home|"
               "success in ventures, vehicles, money from abroad > poor food and little comfort, doubtful income, displeasure of authority, "
               "hostility in the family|"
               "vehicles, money, marriage, music, learned company > strife in the family, friction with in-laws, money loss|"
               "money, honour, vehicles, helpful friends > hostility from others, distance from relatives, sudden quarrels|"
               "honour, good name, money, happiness with partner and children > loss of honour or money, moves away from home, family disputes|"
               "success in study, marriage, land, influence, money > loss of money or home, fear, strain|"
               "spiritual interest, money, authority over land or groups, foreign contacts, long journeys > theft, hostile authorities, conflict "
               "with siblings, sudden quarrels",
    "Saturn": "position, happiness, family growth, vehicles, support from authority, land > fear of authority, leaving home, theft, mental strain|"
              "respect, reputation, knowledge, money from trade, wellbeing at home, pilgrimage > undertakings spoiled, anxiety, fear|"
              "happiness, money, pilgrimage, right thinking > loss of position, tight money, restrictions, travel, distance from family|"
              "happiness with partner and children, health, support from authority, money > mental strain, loss of position, conflict|"
              "great happiness, support from authority, prosperity, comfort of children > loss of honour, displacement, setbacks in livelihood|"
              "support from authority, vehicles, clothes and ornaments, family happiness > displeasure of authority, money loss, distance "
              "from parents|"
              "money, leadership, support from authority, a new house, happiness with siblings > money loss, theft, injury risk, disputes "
              "with relatives|"
              "money, houses and land, devotion, pilgrimage > quarrels, mental strain, money or property loss, opposition from relatives|"
              "success in undertakings, honour, money, vehicles, learned company > money loss, friction with government, failed undertakings",
    "Mercury": "valuables, knowledge, learning, good name, a new employer or patron, prosperity > loss of money, family conflict, trouble over "
               "official matters|"
               "comfort, a little money, money through travel, good name through learning, meeting peers and seniors > care with vehicles, trouble "
               "with children, theft, bad company|"
               "good conversation, virtue, gains through a friend, property, enterprise, charity > loss of honour, distance from relatives, "
               "mental strain|"
               "support from authority, good fortune, help from friends, land, money > theft, mental strain|"
               "happiness with partner and children, clothes, vehicles, a new house, music, study, gains from abroad > money loss, trouble with "
               "authority, poor choices|"
               "support from authority, peace, lost money recovered, houses, land, good name, dear siblings > mental strain, losses, "
               "worry about siblings|"
               "honour, good name, money, pilgrimage, meeting leaders > money loss, harsh official duties, loss of position or honour|"
               "comfort, money, support from authority, marriage and festivities, scripture, charity > |"
               "wellbeing at home, position, enthusiasm, pilgrimage > trouble from rivals, unclear thinking, distance from relatives, "
               "setback in livelihood",
    "Ketu": "money, support from authority, land, happiness through children > loss of honour, unsettled mind|"
            "support from authority, prosperity > |"
            "money, support from authority, success in undertakings > fear of government, distance from parents|"
            "merit, family happiness, support from authority > mental strain, obstacles, fear, distance from parents|"
            "land, property, support from authority > quarrels, trouble away from home, mental strain|"
            "money, travel, happiness > sudden quarrels, trouble, fear|"
            "money, support from authority, happiness through children, pilgrimage, success > theft, money loss, distance from partner or children|"
            "happiness, travel, success in undertakings > laziness, loss of honour, obstacles, strain|"
            "gains, land, happiness through children, merit, gatherings > ",
    "Venus": "money, honour, support from authority, happiness > theft, injury risk, public trouble, distance from relatives|"
             "money from government or authority, reunion with relatives, comfort of parents > conflict with government, disputes over "
             "inheritance, distress|"
             "vehicles, happiness at home, prosperity > money loss, fear, worry about partner or children|"
             "money, success with land and goods, strong prosperity > loss of status, conflict with government, heavy expenses, loss of land|"
             "happiness, money, success in ventures > hostility, lethargy, losses|"
             "lost money recovered, honour from authority, learning, joy through children > trouble from authority or theft, loss of position, travel|"
             "happiness, reunion with relatives, official honour, a daughter's arrival in the family > lethargy, heavy expenses, wandering|"
             "support from authority, good fortune, children, honest earnings, gatherings > mental strain, living away, business losses|"
             "plenty, success in a contest > theft, unclear thinking, conflict with a partner, failed undertakings",
}
# Where the text says how an antardasha changes as it goes on.
ANTAR_PHASE = {
    ("Sun", "Rahu"): "the first two months or so are the hardest", ("Sun", "Saturn"): "friends drift early, a little happiness "
    "midway, strain late", ("Sun", "Venus"): "average early, gains midway, position less secure late",
    ("Sun", "Ketu"): "gains early, strain midway", ("Moon", "Ketu"): "money loss early, happiness midway",
    ("Rahu", "Mars"): "distress first, happiness in the middle and end", ("Jupiter", "Mercury"): "good early, money loss late",
    ("Jupiter", "Mars"): "harder early, very happy late", ("Jupiter", "Rahu"): "the first five months or so are the most helpful",
    ("Saturn", "Saturn"): "turns favourable towards the end", ("Saturn", "Mercury"): "status and money early, strain later",
    ("Saturn", "Rahu"): "happiness early, trouble with authority midway",
    ("Mercury", "Ketu"): "good in the early and middle parts", ("Mercury", "Moon"): "pilgrimage and inspiration early",
    ("Mercury", "Mars"): "work disrupted early, happiness and money midway, worry about authority late",
    ("Mercury", "Rahu"): "strain early, happiness late", ("Ketu", "Ketu"): "helpful early, separation from relatives late",
    ("Ketu", "Mars"): "helpful early", ("Ketu", "Rahu"): "trouble early, happiness later",
    ("Ketu", "Jupiter"): "good early, strain late", ("Venus", "Moon"): "pleasure early, strain late",
    ("Venus", "Rahu"): "happiness early, strain late", ("Venus", "Saturn"): "strain early",
    ("Venus", "Mercury"): "good early, low energy late", ("Venus", "Ketu"): "hard in the middle, better later",
}

PRATYANTAR = {
    "Sun": "> disagreements, money loss, tension with a partner|> unease, arguments, money loss|"
           "> trouble with authority or rivals, injury and fire risk|> setbacks to money and reputation, low energy|"
           "rivals beaten, success, ornaments and vehicles > |> money loss, heaviness, tiredness|"
           "learning, time with family, good food, respect from authority, spiritual merit > |> quarrels, losses, pressure from rivals|"
           "small gains and uneventful days > little excitement",
    "Moon": "land, good food, money, recognition, happiness > |sharper thinking, respect, family happiness, money > rivals|"
            "prosperity, money through authority > keep risks low|new clothes, spiritual learning, higher standing, ornaments > |"
            "> loss of money or reputation, run-down feeling|good news about children, vehicles, learning, progress > |"
            "> disputes with elders or teachers, loss of ease|money, happiness, good news of a daughter, goodwill of others > |"
            "good food and clothes, rivals beaten, happiness, success > ",
    "Mars": "> rivals, strife, injury risk|> restrictions, money loss, reputation, quarrels|> confusion, sorrow, quarrels, plans failing|"
            "> loss of an employer's or partner's support, worry, quarrels|> unclear thinking, money loss, friends drifting away|"
            "> laziness, injury risk, low energy|> worry about authority, upset digestion|land, money, contentment, friends > |"
            "gains, new clothes, success in what you start > ",
    "Rahu": "> restrictions, injury risk, unreliable friends|respect, vehicles, money coming in > |"
            "> restrictions, loss of ease, worry, aches|gains including through women, success linked to foreign places > |"
            "> poor judgement, obstacles, money loss, quarrels|> vehicle trouble, poor food, sadness in the family|"
            "> worry about children, carelessness, run-down feeling|> agitation, quarrels, loss of respect, worry about father|"
            "> money loss, agitation",
    "Jupiter": "valuables, growth, wellbeing > |land, vehicles, comfort, reserves building up > |learning, clothes, friends, affection > |"
               "> theft, restrictions, quarrels, care near water|varied learning, money, valuables, contentment > |"
               "gains through authority or people close to you, honour > |relief from troubles, vehicles, success > |"
               "> rivals, injury risk, poor digestion|> conflict, worry, money loss, hardship",
    "Saturn": "> tired body, fear of conflict, many small troubles|> unclear thinking, worry, rivals|"
              "> restrictions, loss of position, anxiety|wishes fulfilled, family prosperity, gains through your own effort > |"
              "standing and authority > friction at home|a sharp mind and big new undertakings > low energy, heavy spending|"
              "> drained energy, worry about children, rivals, fire risk|foreign travel > loss of money or land, worry|"
              "> disorder at home, poor supervision, disagreement",
    "Mercury": "a clear mind, learning, money, clothes > |> poor food and digestion, low energy|"
               "gains, a role with authority > a loss through animals or vehicles|> low vitality, mental strain|"
               "a partner, money, good news of a daughter, happiness > |right conduct, wisdom, money > theft, fire and injury risk|"
               "> quarrels, sudden worry, trouble with authority|authority, recognition, learning, prosperity > |> aches, injury risk, money loss",
    "Ketu": "travel abroad > sudden setbacks, money loss|> money loss, strain, headaches|> conflict with friends, defeat, confusion, disputes|"
            "> loss of reputation, confusion, poor food|> falls, fire and injury risk, suspicion of rivals|"
            "> trouble from rivals and petty people|> money loss, distance from partner and friends, upset|"
            "> tired body, small gains, bad news from a friend|> poor concentration, study setbacks, failed tasks",
    "Venus": "vehicles, clothes, valuables, happiness > |a small gain > trouble from authority and rivals|"
             "gains through authority, clothes, ornaments, influence, good news of a daughter > |> quarrels, strain|"
             "> quarrels, sudden worry, trouble from authority and rivals|great gains, position, ornaments, vehicles > |"
             "practical goods and supplies > minor troubles|money, knowledge, administrative power, gains from money lent or deposited > |"
             "some gain in the middle > moving from place to place, worry",
}

SOOKSHMA = {
    "Sun": "> being away from home, loss of position|devotion, steady routine, friendship > |> harshness, strong rivals|"
           "> theft, fire risk, defeat|honour from authority, peace, respect from staff > |> theft, loss of status, distress|"
           "good clothes, unexpected success, enjoyment > |> money loss, trouble with staff or a partner|"
           "happiness with children, friends and partner, money from several sources > ",
    "Moon": "ornaments, land, honour, favour from authority > |> sorrow, conflict with rivals|"
            "> anger from relatives, leaving home, money loss|status, children's progress, happiness > |"
            "> pressure from government, business loss, theft|honour, goods, vehicles, children's progress > |"
            "> harm to livelihood, fire risk|marriage matters, land, fine clothes, good name > |> repeated trouble, losses at work",
    "Mars": "> land loss, mental strain, trouble with relatives|> fear of people, fire risk|devotion, public honour, joy > |"
            "release from a tight spot, money, helpful staff, prosperity > |vehicles, comfort > |> being swayed by others, blame|"
            "enjoyment, good food, wishes fulfilled > |> hostile authority, blocked plans, criticism|"
            "clarity, money, devotion > low energy",
    "Rahu": "> unrest around you, confusion, emptiness|generosity that others praise > tight money|"
            "> temptation to gain unfairly, dependence, bad company|eloquence, public respect > a tired body|"
            "> loss of honour, restrictions, harshness|release from a tight spot, status, money > |calmer temper, comforts > poor digestion|"
            "valuables, money, learning, devotion > |> defeat, anger, restrictions",
    "Jupiter": "sorrow ends, money, worship > |> broken promises, mental strain, loss away from home, relatives opposing|"
               "knowledge, well-earned money, happiness at home > |knowledge, scholarship, worship, devotion to a teacher > |"
               "health, enjoyment, money, family happiness > |> a run-down body|status, children's progress > tired eyes and stomach|"
               "travel abroad > restrictions, confusion|> theft, low energy",
    "Saturn": "> money loss, low family spirits|gains in trade, knowledge, happiness with a partner, land > |> theft, setback in livelihood|"
              "prosperity, training, happiness through children, health, status > |> loss of standing, a quarrel at home|"
              "a keen mind, big undertakings, family joy > low vitality, spending|> drained energy, anxiety, quarrels|"
              "> worry about parents, heavy expense, failed plans|honour, enjoyment, money, status > ",
    "Mercury": "good fortune, honour, money, popularity > |> a wrong turn, fire risk, poor food|"
               "vehicles, money, income linked to water, good name, pleasure > |> displeasure of authority, mistakes, blame|"
               "good fortune, a steady mind, honour, friends and elders > |> burns, dullness, tight money, anxiety|"
               "> defeat by rivals, wrong impressions, worry about authority|household goods, charity, support from authority > |"
               "gains in trade, knowledge, happiness with a partner, wide influence > ",
    "Ketu": "> worry about children or partner, tight money|recovery, money, respect for teachers, reunion with relatives > |"
            "> conflict, land loss, friends in trouble|helpers, victory, good name > |> fear for your position, theft|"
            "> strained relations, loss of a guide|sudden money and status > opposition, loss of land|> needless strain, conflict|"
            "varied company, money > separation, harm from rivals",
    "Venus": "rivals removed, great happiness, good works > |> restlessness, gains and losses in turn|"
             "health, money, gains through travel, growth in learning > |> dullness, hostility, land loss|"
             "> fear of authority, fire risk, displacement, distance from relatives|"
             "success in what you start, property growth, trade profit > |> harassment by rivals, trouble for elders|"
             "family prosperity, business success, money, joy from children and partner > |> run-down feeling, savings lost",
}

HOUSES = {1: "you, your health and direction", 2: "money, family and speech", 3: "effort, siblings and short trips",
          4: "home, property and mother", 5: "children, study and creativity", 6: "service, debts, rivals and routine",
          7: "marriage, partnership and clients", 8: "sudden change, shared money and research", 9: "father, teachers, faith and luck",
          10: "work, status and authority", 11: "income, friends and wishes", 12: "expenses, rest, travel abroad and retreat"}


def split(cell: str) -> tuple[list[str], list[str]]:
    helps, _, strains = cell.partition(">")
    return tuple([p.strip() for p in side.split(", ") if p.strip()] for side in (helps, strains))


def cell(table: dict, longer: str, shorter: str) -> tuple[list[str], list[str]]:
    at = (C.DASHA_ORDER.index(shorter) - C.DASHA_ORDER.index(longer)) % 9
    return split(table[longer].split("|")[at])


def result(helps: list[str], strains: list[str]) -> dict:
    return {k: v for k, v in (("helps", helps), ("strains", strains)) if v}


def lean(found: dict) -> int:
    """+1 if the text only helps, -1 if it only strains, 0 if it does both or neither."""
    return ("helps" in found) - ("strains" in found)


def placement(planets: dict, lord: str, main: str, strength: tuple[int, int, str]) -> tuple[str, str]:
    """Which side of a conditional result applies: Parashara looks at strength, and at the place from the main lord."""
    good, bad, why = strength
    away = house_from(planets[lord]["sign_index"], planets[main]["sign_index"])
    if lord != main and away in (6, 8, 12):
        bad, why = bad + 1, ", ".join(filter(None, [why, f"it is {away}th from {main}"]))
    side = "helps" if good and not bad else "strains" if bad and not good else "both"
    return side, why or "neutral by sign and house"


def activates(chart: dict, lord: str) -> list[str]:
    """The parts of life a period lord stirs up, in everyday words."""
    lagna, house = chart["lagna"]["sign_index"], chart["planets"][lord]["house"]
    rules = [h for h in range(1, 13) if C.SIGN_LORDS[(lagna + h - 1) % 12] == lord]
    return [f"sits in house {house}: {HOUSES[house]}"] + [f"rules house {h}: {HOUSES[h]}" for h in rules]
