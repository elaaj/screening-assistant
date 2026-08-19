"""English-only state-machine tests with mocked LLM responses."""

from unittest.mock import AsyncMock, patch

import pytest

from backend import storage
from backend.agent import _detect_response_language, generate_greeting, process_message
from backend.config import ConversationStage, ConversationStatus, generate_conversation_id


@pytest.fixture(autouse=True)
def setup_db(tmp_path, monkeypatch):
    path = str(tmp_path / "screening.db")
    monkeypatch.setattr("backend.storage.DB_PATH", path)
    monkeypatch.setattr("backend.config.DB_PATH", path)
    storage.init_db()


def make_conversation() -> str:
    conversation_id = generate_conversation_id()
    storage.create_conversation(conversation_id)
    storage.save_message(conversation_id, "assistant", generate_greeting())
    storage.update_conversation(conversation_id, stage=ConversationStage.NAME.value)
    return conversation_id


def llm(value, response="Thanks.", **extra):
    return {
        "field_value": value,
        "response": response,
        "detected_language": extra.get("detected_language", "en"),
        "response_language": extra.get("response_language", "en"),
        "exit_intent": extra.get("exit_intent", False),
        "is_offensive": extra.get("is_offensive", False),
        "sentiment": extra.get("sentiment", "neutral"),
    }


def patch_llm(responses):
    return patch("backend.agent.call_llm", new_callable=AsyncMock, side_effect=responses)


def test_new_greeting_and_language_are_english():
    greeting = generate_greeting("unsupported")
    assert "AsterVale" in greeting
    assert "field technicians" in greeting
    assert "other language" not in greeting
    assert _detect_response_language("Any input is normalized") == "en"


@pytest.mark.asyncio
async def test_happy_path_qualified_with_systems():
    cid = make_conversation()
    responses = [
        llm("Elliot Morgan"), llm(True), llm("Manchester"), llm("full-time"),
        llm("morning"), llm(4), llm(["FieldNest", "WorkRelay"]), llm("2026-09-01"),
    ]
    with patch_llm(responses), patch("backend.agent.finalize_conversation", new_callable=AsyncMock):
        result = None
        for text in ["My name is Elliot Morgan", "Yes", "Manchester", "Full-time", "Morning", "Four years", "FieldNest and WorkRelay", "2026-09-01"]:
            result = await process_message(cid, text)
    assert result["status"] == ConversationStatus.QUALIFIED
    assert result["language"] == "en"
    data = storage.get_conversation(cid)["extracted_data"]
    assert data["city_zone"] == "Manchester"
    assert data["experience_platforms"] == ["FieldNest", "WorkRelay"]


@pytest.mark.asyncio
async def test_no_license_is_hard_disqualification():
    cid = make_conversation()
    with patch_llm([llm("Priya Nair"), llm(False)]), patch("backend.agent.finalize_conversation", new_callable=AsyncMock):
        await process_message(cid, "Priya Nair")
        result = await process_message(cid, "No, I do not have a license")
    assert result["status"] == ConversationStatus.DISQUALIFIED
    assert "AsterVale" in result["response"]
    assert storage.get_conversation(cid)["extracted_data"]["disqualification_reason"] == "no_license"


@pytest.mark.asyncio
async def test_unsupported_city_is_hard_disqualification():
    cid = make_conversation()
    with patch_llm([llm("Marcus Reed"), llm(True), llm("Belfast")]), patch("backend.agent.finalize_conversation", new_callable=AsyncMock):
        await process_message(cid, "Marcus Reed")
        await process_message(cid, "Yes")
        result = await process_message(cid, "Belfast")
    assert result["status"] == ConversationStatus.DISQUALIFIED
    assert storage.get_conversation(cid)["extracted_data"]["disqualification_reason"] == "outside_area"


@pytest.mark.asyncio
async def test_zero_experience_skips_systems_stage():
    cid = make_conversation()
    responses = [llm("Chloe Bennett"), llm(True), llm("Dublin"), llm("weekends"), llm("flexible"), llm(0), llm("ASAP")]
    with patch_llm(responses), patch("backend.agent.finalize_conversation", new_callable=AsyncMock):
        for text in ["Chloe Bennett", "Yes", "Dublin", "Weekends", "Flexible", "No experience", "ASAP"]:
            result = await process_message(cid, text)
    assert result["status"] == ConversationStatus.QUALIFIED
    assert result["stage"] == ConversationStage.CLOSING
    assert storage.get_conversation(cid)["extracted_data"]["experience_years"] == 0


@pytest.mark.asyncio
async def test_faq_interruption_reasks_current_stage_without_retry():
    cid = make_conversation()
    faq_match = {"answer": "Required tools are provided where the assignment needs them.", "question": "What tools do I need?", "score": .88, "category": "travel_equipment", "id": "travel_03"}
    with patch("backend.agent.faq.search", return_value=faq_match), patch_llm([llm(None, "Required tools are provided.")]):
        result = await process_message(cid, "Do you provide tools?")
    assert result["stage"] == ConversationStage.NAME.value
    assert "Required tools" in result["response"]
    assert storage.get_field_attempts(cid, "full_name") == 0


@pytest.mark.asyncio
async def test_withdrawal_confirmation_and_terminal_response():
    cid = make_conversation()
    result = await process_message(cid, "stop")
    assert result["status"] == ConversationStatus.IN_PROGRESS
    with patch("backend.agent.finalize_conversation", new_callable=AsyncMock):
        result = await process_message(cid, "yes")
    assert result["status"] == ConversationStatus.WITHDRAWN
    assert result["language"] == "en"


@pytest.mark.asyncio
async def test_offensive_input_warns_then_terminates():
    cid = make_conversation()
    first = await process_message(cid, "This is bullshit")
    assert first["status"] == ConversationStatus.IN_PROGRESS
    with patch("backend.agent.finalize_conversation", new_callable=AsyncMock):
        second = await process_message(cid, "You are a useless bot")
    assert second["status"] == ConversationStatus.DISQUALIFIED
    assert storage.get_conversation(cid)["extracted_data"]["disqualification_reason"] == "offensive_behavior"


@pytest.mark.asyncio
async def test_model_language_metadata_cannot_switch_output_language():
    cid = make_conversation()
    with patch_llm([llm("Jordan Blake", detected_language="unsupported", response_language="unsupported", response="Thanks, Jordan.")]):
        result = await process_message(cid, "My name is Jordan Blake")
    assert result["language"] == "en"
    assert storage.get_conversation(cid)["language"] == "en"
    assert all(message["language"] in ("en", None) for message in storage.get_messages(cid))


@pytest.mark.asyncio
async def test_terminal_conversation_rejects_new_message_in_english():
    cid = make_conversation()
    storage.update_conversation(cid, status=ConversationStatus.QUALIFIED.value)
    result = await process_message(cid, "Hello again")
    assert result["status"] == ConversationStatus.QUALIFIED
    assert result["language"] == "en"
    assert "already ended" in result["response"]
