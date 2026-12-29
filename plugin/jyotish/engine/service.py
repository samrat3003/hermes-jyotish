"""What the bot can do, independent of Hermes. Every method takes the asking account first."""
import re
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from . import chart as charts
from . import jaimini, matching, monthly, muhurta, panchang, places, synthesis, transits, vargas
from .places import Place
from .store import Store, StoreError


def parse_date(text: str) -> date:
    try:
        return date.fromisoformat(text.strip())
    except (ValueError, AttributeError):
        raise ValueError(f"'{text}' is not a date in YYYY-MM-DD form.") from None


def parse_time(text: str) -> time:
    try:
        return time.fromisoformat(text.strip())
    except (ValueError, AttributeError):
        raise ValueError(f"'{text}' is not a 24-hour time in HH:MM form.") from None


def chart_text(name: str, chart: dict) -> str:
    return charts.as_text(name, chart) + vargas.as_text(chart) + jaimini.as_text(chart)


class Service:
    def __init__(self, store: Store, now=lambda: datetime.now().astimezone()):
        self.store, self.now = store, now

    # --- helpers -----------------------------------------------------------------------------------------------
    @staticmethod
    def _place(args: dict, prefix: str) -> Place | None:
        text = (args.get(prefix) or "").strip()
        if args.get("latitude") is not None and args.get("longitude") is not None and prefix == "birth_place":
            if not args.get("time_zone"):
                raise ValueError("Coordinates also need a time zone, such as Asia/Kolkata.")
            return places.from_coordinates(text, args["latitude"], args["longitude"], args["time_zone"])
        return places.find(text) if text else None

    @staticmethod
    def _home(person: dict) -> Place:
        profile = person["profile"]
        return Place(**(profile.get("current_place") or profile["birth_place"]))

    def _calculate(self, birth: dict) -> dict:
        born = parse_date(birth["date"])
        place = Place(**birth["place"])
        if born > transits.local_today(place, self.now()):
            raise ValueError("The birth date is in the future.")
        if born.year < 1800:
            raise ValueError("Birth dates before 1800 are not supported.")
        at = parse_time(birth["time"]) if birth.get("time") else None
        return charts.calculate(born, at, place, birth.get("clock_repeat"))

    def _save(self, owner, profile, folder=None) -> dict:
        chart = self._calculate({"date": profile["birth_date"], "time": profile["birth_time"],
                                 "place": profile["birth_place"], "clock_repeat": profile.get("clock_repeat")})
        text = chart_text(profile["name"], chart)
        path = self.store.save_person(owner, profile, chart, text, folder)
        return {"saved": profile["name"], "folder": path.name, "birth_place_used": profile["birth_place"],
                "daily_place_used": (profile.get("current_place") or profile["birth_place"])["label"], "chart_text": text}

    # --- profiles ----------------------------------------------------------------------------------------------
    def create_profile(self, owner: str, args: dict) -> dict:
        name = " ".join(str(args["name"]).split())
        if len(name) > 60:
            raise ValueError("Use a name of 60 characters or fewer.")
        birth_place = self._place(args, "birth_place")
        if birth_place is None:
            raise ValueError("The place of birth is needed.")
        if not args.get("birth_time") and not args.get("birth_time_unknown"):
            raise ValueError("Ask for the birth time. If nobody knows it, set birth_time_unknown to true.")
        current = self._place(args, "current_place")
        return self._save(owner, {
            "name": name, "birth_date": parse_date(args["birth_date"]).isoformat(),
            "birth_time": args.get("birth_time") or None, "clock_repeat": args.get("clock_repeat"),
            "gender": args.get("gender"),
            "birth_place": birth_place.as_dict(), "current_place": current.as_dict() if current else None,
            "created": self.now().isoformat(timespec="seconds")})

    def update_profile(self, owner: str, args: dict) -> dict:
        person = self.store.find(owner, args["name"])
        if not person["owned"]:
            raise StoreError("Only the account that created this profile can change it.")
        profile = dict(person["profile"])
        for key in ("birth_date", "birth_time", "clock_repeat", "gender"):
            if args.get(key) is not None:
                profile[key] = args[key]
        if args.get("birth_time_unknown"):
            profile["birth_time"] = None
        for key in ("birth_place", "current_place"):
            place = self._place(args, key)
            if place:
                profile[key] = place.as_dict()
        profile["updated"] = self.now().isoformat(timespec="seconds")
        return self._save(owner, profile, person["folder"])

    def list_profiles(self, owner: str, args: dict) -> dict:
        return {"profiles": [{"name": p["profile"]["name"], "born": p["profile"]["birth_date"],
                              "time_known": bool(p["profile"]["birth_time"]), "yours": p["owned"]}
                             for p in self.store.list_people(owner)]}

    def get_chart(self, owner: str, args: dict) -> dict:
        person = self.store.find(owner, args["name"])
        chart = self.store.chart(person)
        return {"name": person["profile"]["name"], "chart": chart, "chart_text": chart_text(person["profile"]["name"], chart),
                "running_dasha": charts.running_dasha(chart, self.now()), "jaimini": jaimini.summary(chart, self.now()),
                "divisional_charts": vargas.all_vargas(chart)}

    def divisional_text(self, owner: str, name: str, code: str) -> str:
        """One divisional chart as text, for /kundli name D7."""
        person = self.store.find(owner, name)
        chart = self.store.chart(person)
        if code not in vargas.VARGAS:
            raise ValueError(f"{code} is not available. Choose from: {', '.join(vargas.VARGAS)}.")
        if not chart["time_known"]:
            raise ValueError("Divisional charts need a birth time, and this one is unknown.")
        return f"{person['profile']['name']}\n" + vargas.as_text(chart, (code,)).lstrip()

    def delete_profile(self, owner: str, args: dict) -> dict:
        person = self.store.find(owner, args["name"])
        if args.get("confirmed") is not True:
            return {"needs_confirmation": f"This permanently deletes {person['profile']['name']}'s birth details, chart "
                                          "and conversation history. Ask the user to confirm."}
        return {"deleted": person["profile"]["name"], "cancel_jobs": self.store.delete_person(owner, person)}

    def share_profile(self, owner: str, args: dict) -> dict:
        other = str(args["telegram_user_id"]).strip()
        if not other.isdigit():
            raise ValueError("A numeric Telegram user ID is needed, not a username.")
        person = self.store.find(owner, args["name"])
        allow = args.get("allow", True)
        self.store.share(owner, person, f"telegram-{other}", allow)
        return {"name": person["profile"]["name"], "telegram_user_id": other, "has_access": allow}

    def history(self, owner: str, args: dict) -> dict:
        person = self.store.find(owner, args["name"])
        return {"name": person["profile"]["name"],
                "interactions": self.store.history(person, owner, int(args.get("limit") or 10))}

    # --- readings ----------------------------------------------------------------------------------------------
    def reading(self, owner: str, args: dict) -> dict:
        """Parashari, Jaimini and nakshatra evidence for a topic and date."""
        person = self.store.find(owner, args["name"])
        chart = self.store.chart(person)
        place = self._place(args, "place") or self._home(person)
        today = transits.local_today(place, self.now())
        on = parse_date(args["date"]) if args.get("date") else today
        daily = transits.daily(chart, on, place, self.now() if on == today else None)
        self.store.save_daily(person, on.isoformat(), daily)
        natal = {k: chart[k] for k in ("time_known", "lagna", "planets", "houses", "yogas", "mangal_dosha", "warnings")
                 if k in chart}
        if "ashtakavarga" in chart:
            natal["sarvashtakavarga_from_aries"] = chart["ashtakavarga"]["Sarva"]
        moment = self.now() if on == today else datetime.combine(on, time(12), ZoneInfo(place.tz))
        jaimini_chart = jaimini.summary(chart, moment)
        combined = synthesis.combine(chart, args.get("topic") or "general", daily["dasha"],
                                     (jaimini_chart or {}).get("chara_dasha"), daily["transits"],
                                     person["profile"].get("gender"))
        recent = [{k: str(r.get(k, ""))[:400] for k in ("at", "question", "answer")}
                  for r in self.store.history(person, owner, 3)]
        return {"name": person["profile"]["name"], "date": on.isoformat(), "is_today": on == today,
                "combined": combined, "jaimini": jaimini_chart, "natal": natal, "daily": daily, "recent_interactions": recent}

    def monthly(self, owner: str, args: dict) -> dict:
        """A month either side of today cut at this person's dasha dates, or a named calendar month."""
        person = self.store.find(owner, args["name"])
        chart, place = self.store.chart(person), self._place(args, "place") or self._home(person)
        today = transits.local_today(place, self.now())
        topic, gender = args.get("topic") or "general", person["profile"].get("gender")
        if topic not in synthesis.TOPICS:
            raise ValueError(f"Unknown topic '{topic}'. Choose from: {', '.join(synthesis.TOPICS)}.")
        recent = [{k: str(r.get(k, ""))[:400] for k in ("at", "question", "answer")}
                  for r in self.store.history(person, owner, 3)]
        answer = lambda found: {"name": person["profile"]["name"], **found, "recent_interactions": recent}
        text = str(args.get("month") or "").strip().lower()
        if not text:
            return answer(monthly.around(chart, today, place, self.now(), topic, gender))
        if text in ("this", "current"):
            first = today.replace(day=1)
        elif text == "next":
            first = (today.replace(day=1) + timedelta(days=32)).replace(day=1)
        elif re.fullmatch(r"\d{4}-\d{2}", text):
            first = parse_date(f"{text}-01")
        else:
            raise ValueError(f"'{text}' is not a month. Use YYYY-MM, this or next.")
        born = parse_date(person["profile"]["birth_date"])
        if first <= born or first.year > born.year + 119:
            raise ValueError("Choose a month after the birth, within 119 years of it.")
        return answer(monthly.reading(chart, first, place, self.now(), topic, gender))

    def monthly_text(self, owner: str, name: str, month: str | None) -> str:
        found = self.monthly(owner, {"name": name, "month": month})
        return monthly.as_text(found["name"], found)

    def match_charts(self, owner: str, args: dict) -> dict:
        groom, bride = (self.store.find(owner, args[k]) for k in ("groom", "bride"))
        if groom["folder"] == bride["folder"]:
            raise ValueError("Two different profiles are needed.")
        return {"groom": groom["profile"]["name"], "bride": bride["profile"]["name"],
                **matching.match(self.store.chart(groom), self.store.chart(bride))}

    def _place_for(self, owner: str, args: dict) -> Place:
        place = self._place(args, "place")
        if place:
            return place
        names = args.get("people") or ([args["name"]] if args.get("name") else [])
        if names:
            return self._home(self.store.find(owner, names[0]))
        raise ValueError("Ask which town this is for: these timings depend on local sunrise.")

    def panchang(self, owner: str, args: dict) -> dict:
        place = self._place_for(owner, args)
        on = parse_date(args["date"]) if args.get("date") else transits.local_today(place, self.now())
        return panchang.day(on, place).summary()

    def find_muhurta(self, owner: str, args: dict) -> dict:
        place = self._place_for(owner, args)
        people = [self.store.find(owner, n) for n in args.get("people") or []]
        today = transits.local_today(place, self.now())
        start = max(parse_date(args["start_date"]) if args.get("start_date") else today, today)
        found = muhurta.search(args["activity"], start, int(args.get("days") or 30), place,
                               {p["profile"]["name"]: self.store.chart(p) for p in people},
                               args.get("direction") or "", after=self.now())
        uncertain = [p["profile"]["name"] for p in people if not p["profile"]["birth_time"]]
        if uncertain:
            found["caution"] = f"Birth time unknown for {', '.join(uncertain)}: their star check is provisional."
        return found
