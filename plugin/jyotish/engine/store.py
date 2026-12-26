"""One folder per person, grouped by the account that owns them.

<root>/users/<owner>/people/<person>/   profile.json  chart.json  chart.md  interactions.jsonl  daily/<date>.json
<root>/users/<owner>/interactions.jsonl  messages that concerned no saved person
<root>/shares.json                       who may use a chart owned by somebody else
<root>/schedules.json                    scheduled daily briefs
"""
import json
import os
import re
import shutil
import threading
import unicodedata
from datetime import datetime, timezone
from pathlib import Path


class StoreError(ValueError):
    pass


def slug(text: str) -> str:
    """A folder name that cannot leave its parent; keeps non-Latin letters."""
    plain = unicodedata.normalize("NFKC", text).casefold()
    kept = "".join(c if c.isalnum() or unicodedata.category(c) in ("Mn", "Mc") else "-" for c in plain)
    result = re.sub("-+", "-", kept).strip("-")[:60]
    if not result:
        raise StoreError("A name with at least one letter is needed.")
    return result


class Store:
    def __init__(self, root: Path):
        self.root = Path(root)
        self._lock = threading.RLock()

    # --- files -------------------------------------------------------------------------------------------------
    def _folder(self, path: Path) -> Path:
        path.mkdir(parents=True, exist_ok=True, mode=0o700)
        return path

    def _write(self, path: Path, content) -> None:
        text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False, indent=2)
        self._folder(path.parent)
        temporary = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}")
        with open(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(temporary, path)

    def _read(self, path: Path, default=None):
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return default

    def _append(self, path: Path, record: dict) -> None:
        self._folder(path.parent)
        line = json.dumps({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **record}, ensure_ascii=False)
        with self._lock, open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8") as f:
            f.write(line + "\n")

    # --- people ------------------------------------------------------------------------------------------------
    def _people(self, owner: str) -> Path:
        return self.root / "users" / slug(owner) / "people"

    def list_people(self, owner: str) -> list[dict]:
        """Own profiles first, then profiles shared with this account."""
        rows = [{"folder": p.parent, "owned": True, "profile": self._read(p)}
                for p in sorted(self._people(owner).glob("*/profile.json"))]
        for share in self._read(self.root / "shares.json", []):
            path = self._people(share["owner"]) / share["person"] / "profile.json"
            if share["with"] == slug(owner) and path.exists():
                rows.append({"folder": path.parent, "owned": False, "profile": self._read(path)})
        return rows

    def find(self, owner: str, name: str) -> dict:
        """The one accessible person this name refers to: exact name first, then an unambiguous part of a name."""
        people = self.list_people(owner)
        if not people:
            raise StoreError("No profiles are saved yet. Create one first with name, birth date, time and place.")
        wanted = slug(name)
        exact = [p for p in people if p["folder"].name == wanted]
        partial = [p for p in people if wanted in p["folder"].name.split("-")]
        found = [p for p in exact if p["owned"]] or exact or partial
        if len(found) == 1:
            return found[0]
        names = ", ".join(p["profile"]["name"] for p in (found or people))
        raise StoreError(f"'{name}' matches several profiles: {names}. Ask which one." if found else
                         f"No profile called '{name}'. Saved profiles: {names}.")

    def save_person(self, owner: str, profile: dict, chart: dict, chart_text: str, folder: Path | None = None) -> Path:
        with self._lock:
            new = folder is None
            folder = folder or self._people(owner) / slug(profile["name"])
            if new and (folder / "profile.json").exists():
                raise StoreError(f"A profile for '{profile['name']}' already exists. Update it, or use a fuller name.")
            shutil.rmtree(folder / "daily", ignore_errors=True)  # computed from the old birth details
            self._write(folder / "chart.json", chart)
            self._write(folder / "chart.md", chart_text)
            self._write(folder / "profile.json", profile)
        return folder

    def chart(self, person: dict) -> dict:
        return self._read(person["folder"] / "chart.json")

    def save_daily(self, person: dict, day: str, data: dict) -> None:
        self._write(person["folder"] / "daily" / f"{slug(day)}.json", data)

    def delete_person(self, owner: str, person: dict) -> list[str]:
        """Remove the whole folder, its shares and its schedules. Returns the cancelled schedule ids."""
        if not person["owned"]:
            raise StoreError("Only the account that created this profile can delete it.")
        with self._lock:
            key = (slug(owner), person["folder"].name)
            shares = self._read(self.root / "shares.json", [])
            self._write(self.root / "shares.json", [s for s in shares if (s["owner"], s["person"]) != key])
            jobs = self.schedules()
            dropped = [j for j, s in jobs.items() if (s["person_owner"], s["person"]) == key]
            self._write(self.root / "schedules.json", {j: s for j, s in jobs.items() if j not in dropped})
            shutil.rmtree(person["folder"])
        return dropped

    # --- interactions ------------------------------------------------------------------------------------------
    def log(self, owner: str, folders: list[Path], record: dict) -> None:
        for folder in folders or [self.root / "users" / slug(owner)]:
            if folders and not (folder / "profile.json").exists():
                continue  # deleted during this turn: do not bring the folder back
            self._append(folder / "interactions.jsonl", {"by": slug(owner), **record})

    def history(self, person: dict, viewer: str, limit: int = 10) -> list[dict]:
        """Recent interactions. Somebody a chart is shared with sees only their own conversations about it."""
        path = person["folder"] / "interactions.jsonl"
        if not path.exists():
            return []
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        return [r for r in rows if person["owned"] or r["by"] == slug(viewer)][-max(1, min(limit, 50)):]

    # --- sharing and schedules ---------------------------------------------------------------------------------
    def share(self, owner: str, person: dict, other: str, allow: bool) -> None:
        if not person["owned"]:
            raise StoreError("Only the account that created this profile can share it.")
        entry = {"owner": slug(owner), "person": person["folder"].name, "with": slug(other)}
        with self._lock:
            shares = [s for s in self._read(self.root / "shares.json", []) if s != entry]
            self._write(self.root / "shares.json", shares + [entry] if allow else shares)

    def schedules(self) -> dict:
        return self._read(self.root / "schedules.json", {})

    def add_schedule(self, job_id: str, owner: str, person: dict, at: str, tz: str) -> None:
        with self._lock:
            person_owner = person["folder"].parents[1].name
            jobs = self.schedules() | {job_id: {"owner": slug(owner), "person_owner": person_owner,
                                                "person": person["folder"].name, "time": at, "time_zone": tz}}
            self._write(self.root / "schedules.json", jobs)

    def take_schedules(self, owner: str, person: dict) -> list[str]:
        """Remove and return this account's schedules for a person."""
        with self._lock:
            jobs = self.schedules()
            mine = [j for j, s in jobs.items() if s["owner"] == slug(owner) and s["person"] == person["folder"].name
                    and s["person_owner"] == person["folder"].parents[1].name]
            self._write(self.root / "schedules.json", {j: s for j, s in jobs.items() if j not in mine})
        return mine
