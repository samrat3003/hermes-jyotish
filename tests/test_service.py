import json
import stat
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from jyotish.engine.service import Service
from jyotish.engine.store import Store, StoreError

ME, OTHER = "telegram-111", "telegram-222"
RAVI = {"name": "Ravi Kumar", "birth_date": "1990-05-15", "birth_time": "10:30", "birth_place": "Vijayawada, India"}
SITA = {"name": "Sita", "birth_date": "1992-08-20", "birth_time": "18:05", "birth_place": "Hyderabad, Telangana"}


@pytest.fixture
def service(tmp_path):
    return Service(Store(tmp_path), now=lambda: datetime(2026, 12, 24, 9, tzinfo=ZoneInfo("Asia/Kolkata")))


def folder(service, owner="telegram-111", person="ravi-kumar"):
    return service.store.root / "users" / owner / "people" / person


def test_create_saves_profile_and_chart_in_a_private_folder(service):
    result = service.create_profile(ME, RAVI)
    files = {p.name for p in folder(service).iterdir()}
    assert files == {"profile.json", "chart.json", "chart.md"}
    assert "Lagna" in result["chart_text"]
    assert stat.S_IMODE((folder(service) / "profile.json").stat().st_mode) == 0o600
    assert stat.S_IMODE(folder(service).stat().st_mode) == 0o700


def test_each_person_has_a_separate_folder(service):
    service.create_profile(ME, RAVI), service.create_profile(ME, SITA)
    assert folder(service).exists() and folder(service, person="sita").exists()


def test_accounts_cannot_see_each_other(service):
    service.create_profile(ME, RAVI)
    assert service.list_profiles(OTHER, {})["profiles"] == []
    for call in (service.get_chart, service.reading, service.history, service.delete_profile):
        with pytest.raises(StoreError):
            call(OTHER, {"name": "Ravi Kumar", "confirmed": True})


def test_name_lookup(service):
    service.create_profile(ME, RAVI)
    assert service.get_chart(ME, {"name": "ravi"})["name"] == "Ravi Kumar"
    service.create_profile(ME, {**RAVI, "name": "Ravi Teja"})
    with pytest.raises(StoreError, match="several"):
        service.get_chart(ME, {"name": "ravi"})
    with pytest.raises(StoreError, match="No profile"):
        service.get_chart(ME, {"name": "Gopal"})


@pytest.mark.parametrize("name", ["../../etc", "..", "/root/x", "a/../../b"])
def test_names_cannot_escape_the_data_folder(service, name):
    try:
        service.create_profile(ME, {**RAVI, "name": name})
    except StoreError:
        return
    assert all(service.store.root in p.parents for p in service.store.root.rglob("profile.json"))
    assert len(list((service.store.root / "users" / ME / "people").iterdir())) == 1


def test_telugu_name_works(service):
    service.create_profile(ME, {**RAVI, "name": "రవి"})
    assert service.get_chart(ME, {"name": "రవి"})["name"] == "రవి"


def test_duplicates_and_bad_input_are_refused(service):
    service.create_profile(ME, RAVI)
    for change, message in (({}, "already exists"), ({"name": "A", "birth_date": "15/05/1990"}, "YYYY-MM-DD"),
                            ({"name": "B", "birth_date": "2030-01-01"}, "future"),
                            ({"name": "C", "birth_time": None}, "birth time"),
                            ({"name": "D", "birth_time": "7pm"}, "24-hour")):
        with pytest.raises(ValueError, match=message):
            service.create_profile(ME, {**RAVI, **change})


def test_update_recalculates_and_drops_stale_daily_files(service):
    service.create_profile(ME, RAVI)
    service.reading(ME, {"name": "ravi"})
    before = service.get_chart(ME, {"name": "ravi"})["chart"]["lagna"]["sign"]
    service.update_profile(ME, {"name": "ravi", "birth_time": "22:30"})
    assert service.get_chart(ME, {"name": "ravi"})["chart"]["lagna"]["sign"] != before
    assert not (folder(service) / "daily").exists()


def test_reading_uses_todays_transits_and_current_place(service):
    service.create_profile(ME, {**RAVI, "current_place": "New York, NY, USA"})
    r = service.reading(ME, {"name": "Ravi"})
    # 09:00 on 24 December in India is still 22:30 on the 23rd in New York.
    assert r["date"] == "2026-12-23" and r["is_today"]
    assert r["daily"]["panchang"]["place"].startswith("New York")
    assert r["daily"]["transits"]["Saturn"]["house_from_moon"]
    assert (folder(service) / "daily" / "2026-12-23.json").exists()


def test_interactions_are_saved_and_fed_back(service):
    service.create_profile(ME, RAVI)
    service.store.log(ME, [folder(service)], {"question": "Career?", "answer": "Saturn..."})
    line = json.loads((folder(service) / "interactions.jsonl").read_text())
    assert line["question"] == "Career?" and line["at"] and line["by"] == ME
    assert service.reading(ME, {"name": "ravi"})["recent_interactions"][0]["answer"] == "Saturn..."


def test_sharing_gives_use_but_not_control_or_others_conversations(service):
    service.create_profile(ME, RAVI)
    service.store.log(ME, [folder(service)], {"question": "private", "answer": "x"})
    service.share_profile(ME, {"name": "ravi", "telegram_user_id": "222"})
    assert service.reading(OTHER, {"name": "ravi"})["recent_interactions"] == []
    service.store.log(OTHER, [folder(service)], {"question": "mine", "answer": "y"})
    assert [r["question"] for r in service.history(OTHER, {"name": "ravi"})["interactions"]] == ["mine"]
    assert len(service.history(ME, {"name": "ravi"})["interactions"]) == 2
    for call, extra in ((service.update_profile, {"birth_time": "01:00"}), (service.delete_profile, {"confirmed": True}),
                        (service.share_profile, {"telegram_user_id": "333"})):
        with pytest.raises(StoreError, match="Only the account"):
            call(OTHER, {"name": "ravi", **extra})
    service.share_profile(ME, {"name": "ravi", "telegram_user_id": "222", "allow": False})
    with pytest.raises(StoreError):
        service.get_chart(OTHER, {"name": "ravi"})


def test_delete_needs_confirmation_and_is_complete(service):
    service.create_profile(ME, RAVI)
    assert "needs_confirmation" in service.delete_profile(ME, {"name": "ravi"})
    assert folder(service).exists()
    person = service.store.find(ME, "ravi")
    service.store.add_schedule("job1", ME, person, "06:30", "Asia/Kolkata")
    assert service.delete_profile(ME, {"name": "ravi", "confirmed": True})["cancel_jobs"] == ["job1"]
    assert not folder(service).exists() and service.store.schedules() == {}
    service.store.log(ME, [folder(service)], {"question": "late", "answer": "z"})
    assert not folder(service).exists()


def test_match_muhurta_and_panchang_by_name(service):
    service.create_profile(ME, RAVI), service.create_profile(ME, SITA)
    m = service.match_charts(ME, {"groom": "ravi", "bride": "sita"})
    assert 0 <= m["total"] <= 36
    assert service.panchang(ME, {"name": "sita"})["place"].startswith("Hyderabad")
    w = service.find_muhurta(ME, {"activity": "vehicle_purchase", "people": ["ravi"], "start_date": "2020-01-01", "days": 60})
    assert w["from"] == "2026-12-24" and w["windows"] and "Ravi Kumar" in w["windows"][0]["people"][0]
    with pytest.raises(ValueError, match="which town"):
        service.panchang(ME, {})


def test_reading_combines_the_three_views_for_the_topic(service):
    service.create_profile(ME, RAVI)
    r = service.reading(ME, {"name": "ravi", "topic": "marriage"})
    assert r["combined"]["parashari"]["house"] == 7 and r["combined"]["jaimini"]["karaka"] == "DK"
    assert r["combined"]["nakshatra"]["birth_star"] and r["jaimini"]["chara_dasha"]["mahadasha"]
    assert service.reading(ME, {"name": "ravi"})["combined"]["topic"] == "general"
    with pytest.raises(ValueError, match="Choose from"):
        service.reading(ME, {"name": "ravi", "topic": "lottery"})


def test_charts_saved_before_jaimini_was_added_still_work(service):
    service.create_profile(ME, RAVI)
    assert "jaimini" not in json.loads((folder(service) / "chart.json").read_text())
    assert "Atmakaraka" in service.get_chart(ME, {"name": "ravi"})["chart_text"]


def test_gender_is_optional_and_only_adds_stri_jataka(service):
    service.create_profile(ME, SITA)
    books = lambda: service.reading(ME, {"name": "sita", "topic": "marriage"})["combined"]["texts"]["books_used"]
    assert "Stri Jataka" not in books()
    service.update_profile(ME, {"name": "sita", "gender": "female"})
    assert "Stri Jataka" in books()
    assert service.reading(ME, {"name": "sita"})["combined"]["consolidated"]["weights_percent"]
