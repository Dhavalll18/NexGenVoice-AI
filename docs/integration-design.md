# One-page integration design — NexGenVoice AI

**Existing booking platform → call orchestration → decision service → booking platform**

```mermaid
flowchart LR
  A[Booking platform] -->|GET tomorrow's visits| B[Orchestrator + queue]
  B -->|Place consented call| C[Telephony provider]
  C -->|Signed DTMF / ASR webhook| D[LangGraph workflow]
  D -->|FAQ retrieval| E[Versioned knowledge base]
  D --> F[Deterministic scheduler]
  F -->|Atomic reservation| G[(PostgreSQL)]
  D -->|Audit transcript| H[(MongoDB)]
  F -->|Handoff| I[Operator queue]
  F -->|Booking updated event| A
  D -. sampled traces .-> J[LangSmith]
```

| Surface | Proposed contract (design only) |
|---|---|
| Booking API | GET /v1/visits?date=; GET /v1/technicians/availability; GET /v1/waitlist; PATCH /v1/visits/{id} with expected version |
| Telephony | POST /v1/calls; POST /webhooks/call-events (event_id, call_id, DTMF/ASR, status); verify signature and deduplicate |
| Human queue | POST /v1/handoffs (visit id, structured details, source, reason, urgency); operator closes after review |
| Database | PostgreSQL: customers, consent, visits, technicians, waiting_list, reservations, call_responses, outbox. MongoDB: transcript, extraction, decisions. |
| Reliability | Retry transient failures with exponential backoff and capped attempts; no-answer remains pending; dead-letter terminal failures; use event IDs and idempotency keys. |
| Scheduling race | One transaction: lock/compare booking version, check unique technician + date + slot, write reservation and outbox, commit; conflict returns alternatives. |
| Privacy | Consent gate before dial; immediate opt-out suppression; least-privilege access, retention limits, transcript redaction, no real customer data in demo. |

Mock implementation runs isolated simulations. Real telephony, signed webhooks, queue,
outbox and booking-platform integration are *design-only* as permitted by the brief.
