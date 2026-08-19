# AsterVale screening workflow

This document describes the implemented English-only screening flow for AsterVale mobile field technicians. AsterVale and the systems named in the scenarios are fictional demonstration entities.

## Candidate journey

The assistant opens with a short introduction, then collects the same stable JSON fields used by the API: `full_name`, `driver_license`, `city_zone`, `availability`, `preferred_schedule`, `experience_years`, `experience_platforms`, and `start_date`.

```mermaid
flowchart LR
    A[Greeting] --> B[Name]
    B --> C{Driver's license?}
    C -- No --> X[Disqualified]
    C -- Yes --> D{Supported service city?}
    D -- No --> X
    D -- Yes --> E[Availability]
    E --> F[Preferred schedule]
    F --> G[Experience years]
    G -- Zero --> I[Start date]
    G -- More than zero --> H[Experience systems]
    H --> I
    I --> J{Required fields complete?}
    J -- Yes --> Q[Qualified]
    J -- No --> R[Needs review]
```

The sequence is controlled by `backend.config`, while `backend.agent` owns orchestration, guardrails, FAQ interruptions, persistence, and finalization. An unclear answer is retried up to the configured clarification limit, then recorded as missing so the final state can be `needs_review`.

## Hard decisions and interruptions

- A missing driver's license is a hard disqualifier.
- A clear city outside the 20-city UK/Ireland service list is a hard disqualifier.
- Zero experience skips `experience_platform` in the runtime flow, but the JSON field remains available for compatibility.
- A candidate can ask an English FAQ question at any stage. Retrieval answers the question and re-asks the current stage without consuming a clarification attempt.
- Stop intent asks for confirmation; the UI stop action uses the immediate `[STOP]` signal.
- Offensive input receives one warning and repeated abuse ends the screening as `disqualified` with `offensive_behavior`.

## Runtime boundaries

FastAPI routes, response field names, statuses, and storage tables remain stable. New conversations and messages use `en`; the database language columns remain so historical records and clients do not need a schema migration. TTS uses an English UK Edge voice and Whisper transcribes English with a forced-English fallback.

## State and analytics

SQLite stores conversation state, messages, field attempts, summaries, and internal event data. APScheduler can re-engage idle `in_progress` records, then marks them abandoned after the configured inactivity window. Analytics aggregate status, qualification, disqualification reasons, stage drop-off, turns, and sentiment without changing the screening contract.
