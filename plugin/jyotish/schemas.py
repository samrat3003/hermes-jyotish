"""What the model sees for each tool."""
from .engine.muhurta import ACTIVITIES
from .engine.synthesis import TOPICS

_S = lambda text: {"type": "string", "description": text}
_NAME = _S("The person's name, or an unambiguous part of it")
_DATE = _S("YYYY-MM-DD. Leave out for today")
_TOWN = "'Town, State, Country'"

_BIRTH = {
    "birth_date": _S("YYYY-MM-DD. If the user's date could be read as either day-first or month-first, ask"),
    "birth_time": _S("Local clock time at birth, 24-hour HH:MM"),
    "birth_time_unknown": {"type": "boolean", "description": "Only when the user says nobody knows the birth time"},
    "birth_place": _S(f"{_TOWN}, as the user gave it"),
    "latitude": {"type": "number", "description": "Only if the town is not found; then give all of latitude, longitude, time_zone"},
    "longitude": {"type": "number"}, "time_zone": _S("IANA zone for those coordinates, e.g. Asia/Kolkata"),
    "clock_repeat": {"type": "integer", "enum": [0, 1], "description": "Only if told the time happened twice: 0 first, 1 second"},
    "gender": {"type": "string", "enum": ["female", "male"], "description": "Only if the user says it; never guess it from a "
               "name. It only decides whether Stri Jataka is consulted"},
    "current_place": _S(f"Where the person lives now, {_TOWN}. Daily timings use it instead of the birth place"),
}


def _tool(name, description, properties, required=()):
    return {"name": f"jyotish_{name}", "description": description,
            "parameters": {"type": "object", "properties": properties, "required": list(required)}}


SCHEMAS = [
    _tool("create_profile", "Save a new person and calculate their birth chart. Needs name, date, time and place of birth; "
          "ask for whatever is missing.", {"name": _S("Full name"), **_BIRTH}, ["name", "birth_date", "birth_place"]),
    _tool("update_profile", "Correct birth details or set where a person lives now. Recalculates the chart.",
          {"name": _NAME, **_BIRTH}, ["name"]),
    _tool("list_profiles", "List the people this user has saved or been given access to.", {}),
    _tool("get_chart", "The full birth chart: positions, houses, divisional charts (D2 D3 D4 D7 D9 D10 D12 D24 D60), dashas, ashtakavarga, yogas, and Jaimini karakas and padas.",
          {"name": _NAME}, ["name"]),
    _tool("reading", "Weighted Parashari, divisional chart, Jaimini, nakshatra, classical text and Lal Kitab evidence for a topic, with that day's transits, panchang and recent "
          "conversations. Call this before "
          "every prediction, forecast or daily brief, even when an earlier result is in the conversation: transits change.",
          {"name": _NAME, "topic": {"type": "string", "enum": list(TOPICS), "description": "What is being asked. "
                                    "Use general for a daily brief or a broad question"},
           "date": _DATE, "place": _S(f"Only if the person is somewhere else that day, {_TOWN}")}, ["name"]),
    _tool("monthly", "Predictions by date. Without `month`: one month before today to one month after, split at this person's "
          "own dasha dates. With `month`: that calendar month. Call it for any monthly prediction, or a question about the "
          "weeks around now, instead of the reading tool.",
          {"name": _NAME, "month": _S("Leave out for a monthly prediction around today. Only if the user names a month: YYYY-MM, this or next"),
           "topic": {"type": "string", "enum": list(TOPICS), "description": "Only if the user asks about one topic; "
                     "general covers the whole month"},
           "place": _S(f"Only if the person is somewhere else that month, {_TOWN}")}, ["name"]),
    _tool("match_charts", "Compare two saved charts for marriage: 36-guna Ashtakoota, Rajju, Vedha, Mangal dosha.",
          {"groom": _NAME, "bride": _NAME}, ["groom", "bride"]),
    _tool("panchang", "Panchang and kalas for a day and town: tithi, nakshatra, Rahu Kalam, Yamagandam, Gulika, Dur Muhurtam, "
          "Varjyam, Abhijit, Amrita, Brahma Muhurta, choghadiya, hora.",
          {"date": _DATE, "place": _S(_TOWN), "name": _S("Use this saved person's town instead of a place")}),
    _tool("find_muhurta", "Find auspicious windows for an activity, optionally suited to saved people.",
          {"activity": {"type": "string", "enum": list(ACTIVITIES)}, "start_date": _DATE,
           "days": {"type": "integer", "minimum": 1, "maximum": 120, "description": "Days to search, default 30"},
           "place": _S(f"Where it will happen, {_TOWN}. Defaults to the first person's town"),
           "people": {"type": "array", "items": {"type": "string"}, "description": "Saved people it must suit"},
           "direction": {"type": "string", "enum": ["north", "south", "east", "west"], "description": "Travel only"}},
          ["activity"]),
    _tool("history", "Earlier questions and answers about a person.",
          {"name": _NAME, "limit": {"type": "integer", "minimum": 1, "maximum": 50}}, ["name"]),
    _tool("share_profile", "Let another Telegram user ask about a saved person, or take that access away.",
          {"name": _NAME, "telegram_user_id": _S("Numeric Telegram user ID, given by the user"),
           "allow": {"type": "boolean", "description": "false removes access"}}, ["name", "telegram_user_id"]),
    _tool("delete_profile", "Permanently delete a person and their history.",
          {"name": _NAME, "confirmed": {"type": "boolean", "description": "true only after the user confirms in a separate message"}},
          ["name"]),
    _tool("schedule_daily_brief", "Send this user a daily brief about a person every day by direct message, or stop it.",
          {"name": _NAME, "time": _S("24-hour HH:MM in the person's town, default 06:30"),
           "enabled": {"type": "boolean", "description": "false stops the daily brief"}}, ["name"]),
]
