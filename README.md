# AsterVale Technician Screening

AsterVale Technician Screening is an English-only FastAPI application for screening mobile field technicians across selected cities in the UK and Ireland. It preserves the API contract, screening field names, state machine, analytics, SQLite storage, LLM provider chain, and voice architecture while presenting a fictional field-operations scenario.

AsterVale, the candidate scenarios, and the field-service systems named in the sample content are fictional demonstration entities. They are not claims about real employers, vendors, or trademark availability. The MIT license and truthful author attribution remain unchanged.

## Purpose

The service collects a candidate's name, driver's-license signal, service city, availability, preferred schedule, years of experience, systems experience, and earliest start date. A valid license and a supported city are the two hard disqualifiers. Ambiguous answers can end in `needs_review`; zero experience skips the systems follow-up.

The current service cities are London, Birmingham, Manchester, Glasgow, Liverpool, Leeds, Bristol, Edinburgh, Sheffield, Newcastle upon Tyne, Dublin, Cork, Limerick, Galway, Waterford, Drogheda, Swords, Dundalk, Bray, and Kilkenny. Common aliases include Brum, Newcastle, Dublin City, Cork City, Galway City, and Limerick City.

## Candidate journey

1. The assistant greets the candidate and asks for a full name.
2. It checks the driver's license and service city.
3. It collects availability, schedule, experience years, named field-service systems, and start date.
4. FAQ questions can interrupt any stage without consuming a retry.
5. The conversation ends as `qualified`, `disqualified`, `needs_review`, `withdrawn`, or `abandoned`.

See the implemented flow in [screening_workflow.md](docs/screening_workflow.md).

## Architecture

- FastAPI exposes the unchanged REST routes and serves the browser UI.
- `backend/agent.py` coordinates state transitions, field validation, guardrails, FAQ interruptions, and finalization.
- SQLite stores conversations, messages, field attempts, summaries, and analytics inputs.
- Azure OpenAI and OpenRouter are supported through the existing provider chain.
- FAQ retrieval embeds 48 English entries once with `sentence-transformers/all-MiniLM-L6-v2` and uses cosine similarity without a vector database.
- Whisper via faster-whisper provides English speech-to-text; edge-tts provides an English UK neural voice, with browser fallbacks.
- APScheduler handles idle-conversation re-engagement and retention scheduling.

## Local setup

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
.venv/bin/uvicorn backend.main:app --reload
```

Open <http://localhost:8000>. The ignored `.venv/` directory is intended for local development. The application creates `data/conversations.db` on startup when `DB_PATH` uses its default.

## Configuration

Copy [.env.example](.env.example) and provide one configured LLM provider:

- `LLM_PROVIDER=azure` with `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, and model settings; or
- `LLM_PROVIDER=openrouter` with `OPENROUTER_API_KEY` and the model fallback settings.

Other useful settings include `DB_PATH`, `FAQ_SIMILARITY_THRESHOLD`, `FAQ_DEVICE`, `STT_MODEL_SIZE`, `STT_DEVICE`, `STT_COMPUTE_TYPE`, `TTS_PROVIDER`, `TTS_EDGE_VOICE_EN`, scheduler intervals, retention, and LLM retry limits. Language inputs are intentionally restricted to `en` or null for compatibility.

## API behavior

The principal routes are:

- `POST /conversations` creates a conversation and returns `conversation_id` plus `greeting_message`.
- `POST /conversations/{id}/messages` processes a candidate message and returns `response`, `status`, `stage`, `extracted_data`, and `language: "en"`.
- `GET /conversations`, `GET /conversations/{id}`, and `GET /conversations/{id}/messages` power history and the sidebar.
- `POST /conversations/{id}/reengage` sends an English nudge for an active conversation.
- `GET /analytics` returns aggregate screening metrics.
- `POST /tts/synthesize` accepts English text and `POST /stt/transcribe` accepts English audio.
- `GET /docs` exposes FastAPI's generated OpenAPI documentation; `/` serves the frontend.

The `language` and `whisper_language` database/request fields remain for schema compatibility, but invalid language values receive ordinary validation errors and no language-switching behavior exists.

## Privacy

Screening data is stored locally in SQLite. Input sanitization, retention purging, and a reset route are included for the demonstration. Production deployment would need authentication, encryption at rest, access controls, audit policy, secrets management, and a reviewed data-retention policy. Do not use the demo with real candidate data without those controls.

## Tests

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m pytest tests/test_api.py tests/test_faq.py -q
```

The suite covers state transitions, hard disqualifiers, ambiguity and needs-review routing, withdrawal, offensive-input handling, re-engagement, storage, analytics, summaries, FAQ retrieval, API validation, and frontend serving. Voice smoke tests require the local model/provider configuration and do not send candidate content to an external service unless configured to do so.

## Deployment

The [Dockerfile](Dockerfile) installs runtime dependencies and starts one Uvicorn worker. Build and run locally with:

```bash
docker compose up --build
```

Mount `data/` only when local persistence is intended. Put the service behind HTTPS and an authenticated reverse proxy before any shared deployment.

## Limitations

This is a demonstration screening workflow, not an ATS, identity-verification service, employment decision engine, or legal compliance system. The proposed ATS connector in [ats_connector_blueprint.md](docs/ats_connector_blueprint.md) is intentionally not implemented. LLM extraction can be wrong, FAQ retrieval is threshold-based, and field technicians still require human review before hiring.
