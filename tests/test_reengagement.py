"""English re-engagement and abandonment tests."""

from datetime import datetime, timedelta, timezone

import pytest

from backend import storage
from backend.config import generate_conversation_id
from backend.reengagement import check_and_reengage, get_reengagement_message, reengage_conversation


@pytest.fixture(autouse=True)
def setup_db(tmp_path, monkeypatch):
    path = str(tmp_path / "reengagement.db")
    monkeypatch.setattr("backend.storage.DB_PATH", path)
    monkeypatch.setattr("backend.config.DB_PATH", path)
    storage.init_db()


def make_idle(hours=0, **values):
    cid = generate_conversation_id()
    storage.create_conversation(cid)
    storage.save_message(cid, "assistant", "Welcome")
    timestamp = datetime.now(timezone.utc) - timedelta(hours=hours)
    storage.update_conversation(cid, last_message_at=timestamp.isoformat(), **values)
    return cid


def test_reengagement_is_english_for_every_compatibility_argument():
    assert "screening" in get_reengagement_message("unsupported").lower()
    assert "screening" in get_reengagement_message().lower()


@pytest.mark.asyncio
async def test_manual_reengagement_saves_english_message():
    cid = make_idle()
    message = await reengage_conversation(cid)
    assert message and "AsterVale" in message
    assert storage.get_messages(cid)[-1]["language"] == "en"


@pytest.mark.asyncio
async def test_scheduler_marks_old_conversations_abandoned(monkeypatch):
    cid = make_idle(hours=4)
    monkeypatch.setattr("backend.reengagement.CONVERSATION_ABANDON_HOURS", 3)
    await check_and_reengage(30)
    assert storage.get_conversation(cid)["status"] == "abandoned"
