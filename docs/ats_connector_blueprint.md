# ATS connector blueprint

This is a proposed integration design, not functionality currently shipped by the local screening service. AsterVale and the example ATS products are fictional demonstration entities.

## Purpose

The screening agent should remain responsible for conversation state and candidate consent. A future connector could publish a completed screening record to HireDock, PeopleHarbor, or TalentSpring after recruiter review.

```mermaid
sequenceDiagram
    participant S as Screening API
    participant O as Connector worker
    participant A as Proposed ATS
    participant R as Recruiter
    S->>O: terminal event + idempotency key
    O->>O: validate schema and redact fields
    O->>A: create/update candidate record
    A-->>O: external id + status
    O-->>S: connector audit result
    A-->>O: status webhook
    O-->>R: review queue update
```

## Proposed payload mapping

| Screening field | Proposed ATS field | Notes |
| --- | --- | --- |
| `full_name` | candidate name | Split only with an explicit ATS rule; preserve the original value. |
| `city_zone` | preferred territory | Use the canonical service-city value. |
| `driver_license` | licence verified | The agent's boolean is a screening signal, not document proof. |
| `availability` | availability pattern | Keep the stable API value. |
| `preferred_schedule` | schedule preference | Keep the stable API value. |
| `experience_years` | relevant experience | Decimal years. |
| `experience_platforms` | systems experience | AsterVale scenario systems are not real vendor endorsements. |
| `start_date` | earliest start | ISO date or `ASAP`. |
| `status` | screening outcome | Only `qualified`, `disqualified`, and `needs_review` should enter recruiter review. |
| `summary` | recruiter notes | Treat generated prose as review support, not an automated hiring decision. |

## Reliability and privacy proposal

Use an outbox table, idempotency key, retry backoff, dead-letter state, and signed webhook verification. Send only fields required by the destination, encrypt credentials, record connector audit events, and give recruiters a way to correct or delete the external record. The proposed connector must not infer protected characteristics or make an automatic employment decision.

## Explicit non-goals

There is no ATS SDK, outbound webhook, background outbox, recruiter authentication, or vendor-specific payload in this repository. The current API ends at local SQLite storage and analytics; implementation of this blueprint requires product, security, and legal review.
