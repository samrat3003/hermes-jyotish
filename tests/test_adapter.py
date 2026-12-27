import json
from types import SimpleNamespace

import pytest

from jyotish.adapter import Adapter
from jyotish.engine.service import Service
from jyotish.engine.store import Store
from jyotish.schemas import SCHEMAS

RAVI = {"name": "Ravi Kumar", "birth_date": "1990-05-15", "birth_time": "10:30", "birth_place": "Vijayawada, India"}


class World:
    def __init__(self, tmp_path):
        self.env, self.run = {}, None
        self.adapter = Adapter(Service(Store(tmp_path)), lambda: self.run, lambda k: self.env.get(k, ""))
        self.root = tmp_path
        self.as_user("111")

    def as_user(self, user):
        self.env = {"HERMES_SESSION_PLATFORM": "telegram", "HERMES_SESSION_ACTOR_ID": user}

    def call(self, action, session="s", **args):
        return json.loads(self.adapter.handler(action)(args, session_id=session, task_id="t"))

    def saved(self, path):
        file = self.root / "users" / path / "interactions.jsonl"
        return [json.loads(x) for x in file.read_text().splitlines()] if file.exists() else []


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


def test_every_schema_has_an_implementation(world):
    for schema in SCHEMAS:
        action = schema["name"].removeprefix("jyotish_")
        assert hasattr(world.adapter, action) or hasattr(world.adapter.service, action), action


def test_the_model_cannot_choose_the_account(world):
    world.call("create_profile", **RAVI)
    world.as_user("222")
    assert world.call("list_profiles", owner="telegram-111", user_id="111") == {"profiles": []}


def test_unidentified_messages_are_refused(world):
    world.as_user("")
    assert "which user" in world.call("list_profiles")["error"]


def test_errors_come_back_as_json_with_candidates(world):
    result = world.call("create_profile", **{**RAVI, "birth_place": "Springfield"})
    assert result["error"] and len(result["candidates"]) > 1
    assert "Missing" in world.call("get_chart")["error"]


def test_exchange_and_follow_up_are_saved_with_the_person(world):
    world.call("create_profile", **RAVI)
    world.adapter.after_reply(session_id="s", user_message="Create Ravi", assistant_response="Done")
    world.adapter.after_reply(session_id="s", user_message="And his career?", assistant_response="...")
    rows = world.saved("telegram-111/people/ravi-kumar")
    assert [(r["kind"], r["question"]) for r in rows] == [("chat", "Create Ravi"), ("follow-up", "And his career?")]


def test_exchanges_about_nobody_are_saved_with_the_account(world):
    world.call("panchang", place="Hyderabad, Telangana")
    world.adapter.after_reply(session_id="s", user_message="Rahu kalam today?", assistant_response="...")
    assert world.saved("telegram-111")[0]["question"] == "Rahu kalam today?"


def test_users_sharing_a_group_session_do_not_mix(world):
    world.call("create_profile", **RAVI)
    world.adapter.after_reply(session_id="s", user_message="a", assistant_response="b")
    world.as_user("222")
    world.adapter.after_reply(session_id="s", user_message="hello", assistant_response="hi")
    assert len(world.saved("telegram-111/people/ravi-kumar")) == 1
    assert world.saved("telegram-222")[0]["question"] == "hello"


def test_scheduled_run_acts_for_the_account_that_scheduled_it(world):
    world.call("create_profile", **RAVI)
    store = world.adapter.service.store
    store.add_schedule("job1", "telegram-111", store.find("telegram-111", "ravi"), "06:30", "Asia/Kolkata")
    world.env, world.run = {}, SimpleNamespace(job_id="job1")
    assert world.call("reading", name="Ravi Kumar")["name"] == "Ravi Kumar"
    world.adapter.after_reply(session_id="s", user_message="prompt", assistant_response="Brief")
    assert world.saved("telegram-111/people/ravi-kumar")[-1]["kind"] == "daily brief"
    world.run = SimpleNamespace(job_id="someone-elses")
    assert "not linked" in world.call("reading", name="Ravi Kumar")["error"]


def test_slash_commands(world):
    world.call("create_profile", **RAVI)
    a, me = world.adapter, SimpleNamespace(user_id="111")
    assert "Ravi Kumar" in a.command(a.people_command)("", platform="telegram", source=me)
    assert "Lagna" in a.command(a.kundli_command)("ravi", platform="telegram", source=me)
    assert "Rahu Kalam" in a.command(a.kaal_command)("ravi", platform="telegram", source=me)
    assert "Hyderabad" in a.command(a.kaal_command)("Hyderabad, Telangana", platform="telegram", source=me)
    assert "No one" in a.command(a.people_command)("", platform="telegram", source=SimpleNamespace(user_id="222"))
    assert "could not tell" in a.command(a.people_command)("", platform="telegram", source=None)


def test_kundli_can_show_one_divisional_chart(world):
    world.call("create_profile", **RAVI)
    kundli = lambda text: world.adapter.command(world.adapter.kundli_command)(
        text, platform="telegram", source=SimpleNamespace(user_id="111"))
    assert "D9 Navamsa" in kundli("ravi") and "D10 Dasamsa" in kundli("ravi")
    assert "Saptamsa" in kundli("Ravi Kumar d7") and "Navamsa" not in kundli("Ravi Kumar d7")
    assert "Choose from" in kundli("ravi D8")
