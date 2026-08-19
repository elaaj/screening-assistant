"""SQLite persistence and analytics tests."""

from datetime import datetime, timedelta, timezone

import pytest

from backend import storage
from backend.config import generate_conversation_id


@pytest.fixture(autouse=True)
def setup_db(tmp_path, monkeypatch):
    path = str(tmp_path / "storage.db")
    monkeypatch.setattr("backend.storage.DB_PATH", path)
    monkeypatch.setattr("backend.config.DB_PATH", path)
    storage.init_db()


def make_conversation():
    cid = generate_conversation_id()
    storage.create_conversation(cid)
    return cid


def test_new_conversation_and_messages_default_to_english():
    cid = make_conversation()
    assert storage.get_conversation(cid)["language"] == "en"
    storage.save_message(cid, "assistant", "Welcome")
    storage.save_message(cid, "user", "Hello")
    assert [m["language"] for m in storage.get_messages(cid)] == ["en", "en"]


def test_extracted_data_attempts_and_listing():
    cid = make_conversation()
    storage.update_extracted_field(cid, "city_zone", "Brum")
    storage.increment_field_attempts(cid, "city_zone")
    storage.increment_field_attempts(cid, "city_zone")
    assert storage.get_conversation(cid)["extracted_data"]["city_zone"] == "Brum"
    assert storage.get_field_attempts(cid, "city_zone") == 2
    assert storage.list_conversations()[0]["id"] == cid


def test_analytics_and_cleanup():
    cid = make_conversation()
    storage.save_message(cid, "assistant", "Hello")
    storage.update_conversation(cid, status="qualified", stage="closing")
    analytics = storage.get_analytics()
    assert analytics["total_conversations"] == 1
    assert analytics["by_status"]["qualified"] == 1
    assert analytics["completion_rate"] == 1.0
    assert storage.delete_all() == 1
    assert storage.get_conversation(cid) is None


def test_idle_conversation_query():
    cid = make_conversation()
    old = (datetime.now(timezone.utc) - timedelta(minutes=90)).isoformat()
    storage.save_message(cid, "user", "Hello")
    storage.update_conversation(cid, last_message_at=old)
    assert storage.get_incomplete_conversations(30)[0]["id"] == cid
