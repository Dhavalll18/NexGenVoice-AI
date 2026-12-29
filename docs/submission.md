# Assignment submission index

**Candidate:** Zala Dhaval  
**Project:** NexGenVoice AI — mock repair-visit confirmation and dispatch  
**Scope:** AI/ML internship assignment; synthetic customer data only, no real calls. AI coding tools were used, as permitted in the assignment.

**[Live reviewer application](https://nexgenvoice-ai-demo.onrender.com)** — deployed with real FastAPI and LangGraph in public mock mode. [API docs](https://nexgenvoice-ai-demo.onrender.com/docs) · [Hosted smoke test](hosted-verification.json). Cold starts on the free hosting plan may take about a minute.

## Deliverables and evidence

| Required item | Where to review |
|---|---|
| Code and setup | [README](../README.md), [Docker Compose](../compose.yaml), [FastAPI](../app/main.py) |
| Interactive voice simulation | [Controller](../web/voice.js), [menu parsing](../web/voice-core.js), [voice regression evidence](voice-verification.json) |
| LangGraph agent graph | [Flow diagram](architecture.md), [engine.py](../app/engine.py) |
| LangChain model and RAG | [intelligence.py](../app/intelligence.py), [actual grounded FAQ example](rag-example.json) |
| Database tables and actual SQL query | [schema.sql](../db/schema.sql), [demo.sql](../db/demo.sql), [query readback](database-query-results.json) |
| Saved MongoDB document and human handoff query | [query readback](database-query-results.json) and [integration verification](integration-verification.json) |
| 8 test cases | [expected vs actual](test-results.json), [automated tests](../tests/test_workflow.py) |
| 10 JSONL samples | [training_examples.jsonl](../data/training_examples.jsonl) (samples only, no fine-tuning) |
| One-page integration design | [PDF](integration-design.pdf), [editable Markdown](integration-design.md) |
| Three-minute demo | Captioned MP4 supplied separately; [candidate narration / review guide](demo-script.md) |
| Two real LangSmith traces | Verified in [live-verification.json](live-verification.json) and [successful CI job](https://github.com/Dhavalll18/NexGenVoice-AI/actions/runs/52395027988); selected trace links are provided separately when shared. |

## Verified results

- 43/43 Python tests passed; 8/8 required scenarios passed. 20/20 menu parsing and 18/18 controller-to-API voice checks passed (simulated DOM/speech events, physical microphone and speaker not independently tested).
- Mobile ASR regression: the reported `AC note cooling Landmark library 4:00 PM` transcript now passes; a narrow correction is logged, the original transcript remains intact, and clarification allows up to two retries.
- 10 calls, 3 technicians, 4 initial waiting requests, 2 ordinary confirmations, 6 human handoffs, 1 pending waitlist offer, 0 double bookings.
- Actual PostgreSQL and MongoDB writes verified in one run. SQL returned 10 schedule rows; MongoDB returned the saved V06 document and six human-review cases. The duplicate-slot insert was rejected.
- Earlier integration run: real Gemini 3.5 Flash-Lite structured extraction: 2/2 English and Hindi confirmation cases; model fallback rejected for the live check.
- One successful LangSmith confirmation and one intentional simulated-provider timeout were verified by provider readback.

## Review workflow

1. Open the live application (or start locally using the README) and run the ten-visit demo. Show evaluation, schedule and human handoffs.
2. Try Voice call mode in a supported browser (English/Hindi speech or text fallback), then reproduce a full-slot conflict and a Hindi confirmation.
3. Show the database schema, query/readback and grounded FAQ response.
4. Review both actual traces; the failure was intentionally simulated.
5. Explain the no-real-telephony scope, isolated test-run uniqueness, and production integration design, including transaction/outbox.

Do not claim actual telephony, paid usage, or trained models. The mock app runs locally or using Docker Compose; the optional Render deployment configuration hosts a public synthetic-data-only demonstration. The Render deployment was verified separately on 29 December 2026 in the hosted browser smoke test. The mobile-first v1.2.2 interface prioritizes an interactive voice call and appointment result; technical audit/structured JSON remain available in expandable panels. The UI exports actual graph results and measured processing time. Dotted AM/PM and the reported “for PM” speech transcription are normalized; clarification requests only the missing field, retains prior supplied context, and never confirms an ambiguous time. Microphone activation is warmed up from the start tap, bounded automatic reconnects recover silent recognizer failures, and Speak now interrupts a stalled prompt. Evidence includes client-reported recognition lifecycle events, not audio recordings. The implementation uses deterministic booking rules rather than allowing an LLM to directly write booking state.
