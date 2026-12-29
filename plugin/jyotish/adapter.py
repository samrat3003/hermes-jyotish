"""Connects the astrology service to Hermes: who is asking, tool calls, logging, slash commands, schedules."""
import json
import logging
import os
import re
import threading
from collections import OrderedDict
from pathlib import Path

from .engine.service import Service, parse_time
from .engine.store import Store

logger = logging.getLogger(__name__)
LOCAL_PLATFORMS = {"", "cli", "tui", "local", "desktop"}
BRIEF_PROMPT = ("Write today's daily brief for {name}. Call jyotish_reading for them first, then follow the daily brief "
                "layout in your instructions. Reply with the brief only.")


class NotIdentified(PermissionError):
    pass


def data_dir() -> Path:
    if os.environ.get("JYOTISH_DATA_DIR"):
        return Path(os.environ["JYOTISH_DATA_DIR"])
    from plugins.plugin_storage import plugin_data_dir
    return Path(plugin_data_dir("jyotish"))


def session_value(name: str) -> str:
    from gateway.session_context import get_session_env
    return str(get_session_env(name, "") or "")


class Adapter:
    def __init__(self, service: Service, cron_run=lambda: None, session=session_value):
        self.service, self.cron_run, self.session = service, cron_run, session
        self._lock = threading.Lock()
        self._turns = OrderedDict()  # (session, owner) -> {"now": folders used this turn, "last": folders used before}

    # --- who is asking -----------------------------------------------------------------------------------------
    def owner(self) -> str:
        """The account behind this call, from Hermes and never from the model."""
        run = self.cron_run()
        if run is not None:
            schedule = self.service.store.schedules().get(run.job_id)
            if schedule is None:
                raise NotIdentified("This scheduled job is not linked to an account.")
            return schedule["owner"]
        platform = self.session("HERMES_SESSION_PLATFORM").lower()
        actor = self.session("HERMES_SESSION_ACTOR_ID")
        if actor and platform not in LOCAL_PLATFORMS:
            return f"{platform}-{actor}"
        if platform in LOCAL_PLATFORMS:
            return "local"
        raise NotIdentified("Could not tell which user sent this. Ask them to send the request again on its own.")

    # --- tools -------------------------------------------------------------------------------------------------
    def handler(self, action: str):
        def call(args: dict, **context) -> str:
            try:
                owner = self.owner()
                method = getattr(self, action, None) or getattr(self.service, action)
                result = method(owner, args or {})
                self._remember(context.get("session_id") or "", owner, args or {})
            except (ValueError, KeyError, PermissionError) as error:
                message = f"Missing {error}" if isinstance(error, KeyError) else str(error)
                result = {"error": message}
                if getattr(error, "candidates", None):
                    result["candidates"] = error.candidates
            except Exception:
                logger.exception("jyotish %s failed", action)
                result = {"error": "The calculation failed. Details are in the server log."}
            return json.dumps(result, ensure_ascii=False, default=str)
        return call

    def _remember(self, session: str, owner: str, args: dict) -> None:
        names = [args[k] for k in ("name", "groom", "bride") if args.get(k)] + list(args.get("people") or [])
        folders = []
        for name in names:
            try:
                folders.append(self.service.store.find(owner, name)["folder"])
            except ValueError:
                pass  # deleted just now, or not a saved person
        with self._lock:
            turn = self._turns.setdefault((session, owner), {"now": [], "last": []})
            turn["now"] += [f for f in folders if f not in turn["now"]]
            self._turns.move_to_end((session, owner))
            while len(self._turns) > 1000:
                self._turns.popitem(last=False)

    def delete_profile(self, owner: str, args: dict) -> dict:
        result = self.service.delete_profile(owner, args)
        self._cancel(result.pop("cancel_jobs", []))
        return result

    def schedule_daily_brief(self, owner: str, args: dict) -> dict:
        person = self.service.store.find(owner, args["name"])
        name = person["profile"]["name"]
        if not owner.startswith("telegram-"):
            raise ValueError("Daily briefs can only be scheduled from Telegram.")
        self._cancel(self.service.store.take_schedules(owner, person))  # one brief per person and account
        if args.get("enabled", True) is False:
            return {"daily_brief": "stopped", "name": name}
        at, place = parse_time(args.get("time") or "06:30"), self.service._home(person)
        from cron.scheduler import create_job_with_scheduler_registration
        job = create_job_with_scheduler_registration(
            prompt=BRIEF_PROMPT.format(name=name), schedule=f"{at.minute} {at.hour} * * *", timezone=place.tz,
            name=f"Daily brief: {name}", deliver=f"telegram:{owner.removeprefix('telegram-')}",
            enabled_toolsets=["jyotish"], wrap_response=False)
        self.service.store.add_schedule(job["id"], owner, person, f"{at:%H:%M}", place.tz)
        return {"daily_brief": "scheduled", "name": name, "time": f"{at:%H:%M}", "time_zone": place.tz,
                "sent_to": "your direct messages"}

    @staticmethod
    def _cancel(job_ids: list[str]) -> None:
        if job_ids:
            from cron.jobs import remove_job
            for job_id in job_ids:
                remove_job(job_id)

    # --- saving every interaction --------------------------------------------------------------------------------
    def after_reply(self, session_id="", user_message="", assistant_response="", **_) -> None:
        """Save the exchange with each person it used, or the person discussed just before for a follow-up."""
        try:
            owner = self.owner()
            with self._lock:
                turn = self._turns.get((session_id or "", owner), {"now": [], "last": []})
                used = turn["now"]
                folders = used or turn["last"]
                turn["now"], turn["last"] = [], folders
            scheduled = self.cron_run() is not None
            self.service.store.log(owner, folders, {
                "kind": "daily brief" if scheduled else "chat" if used or not folders else "follow-up",
                "question": "(scheduled daily brief)" if scheduled else str(user_message),
                "answer": str(assistant_response)})
        except NotIdentified:
            pass  # nobody to file it under
        except Exception:
            logger.exception("could not save the interaction")

    # --- slash commands: answered without the model ----------------------------------------------------------------
    def command(self, action):
        def run(raw_args: str, *, platform: str = "", source=None, **_) -> str:
            user = getattr(source, "user_id", None)
            if user:
                owner = f"{(platform or 'telegram').lower()}-{user}"
            elif (platform or "").lower() in LOCAL_PLATFORMS:
                owner = "local"
            else:
                return "I could not tell who sent this command."
            try:
                return action(owner, raw_args.strip())
            except (ValueError, KeyError) as error:
                return "\n".join([str(error), *getattr(error, "candidates", [])])
        return run

    def people_command(self, owner: str, _text: str) -> str:
        rows = self.service.list_profiles(owner, {})["profiles"]
        return "\n".join(f"• {r['name']}, born {r['born']}" + ("" if r["yours"] else " (shared with you)") for r in rows) \
            or "No one is saved yet. Send me a name with date, time and place of birth."

    def kundli_command(self, owner: str, text: str) -> str:
        name, _, last = text.rpartition(" ")
        if name and re.fullmatch(r"[dD]\d{1,2}", last):
            return self.service.divisional_text(owner, name.strip(), last.upper())
        return self.service.get_chart(owner, {"name": text})["chart_text"] if text else \
            "Usage: /kundli name, or /kundli name D7 for one divisional chart"

    def month_command(self, owner: str, text: str) -> str:
        name, _, last = text.rpartition(" ")
        if name and re.fullmatch(r"\d{4}-\d{2}|this|next", last.lower()):
            return self.service.monthly_text(owner, name.strip(), last)
        return self.service.monthly_text(owner, text, None) if text else \
            "Usage: /month name for a month either side of today, /month name next, or /month name 2027-03"

    def kaal_command(self, owner: str, text: str) -> str:
        if not text:
            return "Usage: /kaal name, or /kaal town"
        try:
            day = self.service.panchang(owner, {"name": text})
        except ValueError:
            day = self.service.panchang(owner, {"place": text})
        show = lambda rows: [f"• {r['name']}: {r['start']} to {r['end']}" for r in rows]
        return "\n".join([f"{day['weekday']}, {day['date']}, {day['place']}",
                          f"Sunrise {day['sunrise']}, sunset {day['sunset']}",
                          *(", then ".join(f"{r['name']} until {r['until']}" for r in day[limb])
                            for limb in ("tithi", "nakshatra")),
                          "", "Good", *show(day["auspicious"]), "", "Avoid", *show(day["inauspicious"])])


def build(ctx) -> Adapter:
    return Adapter(Service(Store(data_dir())), cron_run=ctx.current_cron_execution)
