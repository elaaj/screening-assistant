"""REST contract, validation, and frontend-serving tests."""

from unittest.mock import AsyncMock, patch

import httpx
import pytest
import pytest_asyncio

from backend import storage
from backend.config import ConversationStatus


@pytest.fixture(autouse=True)
def setup_db(tmp_path, monkeypatch):
    path = str(tmp_path / "api.db")
    monkeypatch.setattr("backend.storage.DB_PATH", path)
    monkeypatch.setattr("backend.config.DB_PATH", path)
    storage.init_db()


@pytest_asyncio.fixture
async def client():
    from backend.main import app
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as test_client:
        yield test_client


@pytest.mark.asyncio
async def test_create_greets_in_english_and_persists_en(client):
    response = await client.post("/conversations")
    assert response.status_code == 200
    data = response.json()
    assert "AsterVale" in data["greeting_message"]
    cid = data["conversation_id"]
    assert storage.get_conversation(cid)["language"] == "en"
    assert storage.get_messages(cid)[0]["language"] == "en"


@pytest.mark.asyncio
async def test_message_contract_reports_en(client):
    cid = (await client.post("/conversations")).json()["conversation_id"]
    result = {"field_value":"Jordan Blake","response":"Thanks.","detected_language":"en","response_language":"en","exit_intent":False,"is_offensive":False,"sentiment":"neutral"}
    with patch("backend.agent.call_llm", new_callable=AsyncMock, return_value=result):
        response = await client.post(f"/conversations/{cid}/messages", json={"message":"My name is Jordan Blake"})
    assert response.status_code == 200
    assert response.json()["language"] == "en"


@pytest.mark.asyncio
async def test_unsupported_language_parameters_are_rejected(client):
    cid = (await client.post("/conversations")).json()["conversation_id"]
    assert (await client.post(f"/conversations/{cid}/messages", json={"message":"hello", "whisper_language":"es"})).status_code == 422
    assert (await client.post("/tts/synthesize", json={"text":"hello", "language":"es"})).status_code == 422
    response = await client.post("/stt/transcribe", files={"audio":("voice.webm", b"audio", "audio/webm")}, data={"language":"es"})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_message_validation_and_not_found(client):
    assert (await client.post("/conversations/missing/messages", json={"message":"hello"})).status_code == 404
    cid = (await client.post("/conversations")).json()["conversation_id"]
    assert (await client.post(f"/conversations/{cid}/messages", json={"message":""})).status_code == 422
    assert (await client.post(f"/conversations/{cid}/messages", json={"message":"x" * 451})).status_code == 422


@pytest.mark.asyncio
async def test_frontend_and_openapi_are_served(client):
    from backend.main import app, serve_frontend
    page = await serve_frontend()
    assert str(page.path).endswith("frontend/index.html")
    assert "AsterVale" in app.openapi()["info"]["title"]


@pytest.mark.asyncio
async def test_terminal_conversation_returns_stable_shape(client):
    cid = (await client.post("/conversations")).json()["conversation_id"]
    storage.update_conversation(cid, status=ConversationStatus.QUALIFIED.value)
    response = await client.post(f"/conversations/{cid}/messages", json={"message":"hello again"})
    assert response.status_code == 200
    assert response.json()["status"] == "qualified"
    assert response.json()["language"] == "en"
