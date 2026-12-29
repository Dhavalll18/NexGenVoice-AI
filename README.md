# NexGenVoice AI

**Mock voice-agent orchestration and technician scheduling for repair visits.**

An AI/ML internship assignment prototype by Zala Dhaval. Three LangGraph agents handle customer confirmation, bilingual structured extraction, grounded FAQ answers and conflict-free scheduling. The responsive dashboard exposes each decision, transcript, JSON extraction, human escalation and evaluation result.

## Reviewer quick links

- **[Live application — FastAPI + LangGraph](https://nexgenvoice-ai-demo.onrender.com)** · [API docs](https://nexgenvoice-ai-demo.onrender.com/docs) · [Hosted smoke-test evidence](docs/hosted-verification.json)

- [Assignment submission index](docs/submission.md)
- [Agent flow diagram](docs/architecture.md) · [One-page integration design PDF](docs/integration-design.pdf)
- [8 scenario results](docs/test-results.json) · [10 JSONL examples](data/training_examples.jsonl)
- [Actual SQL and MongoDB query readback](docs/database-query-results.json) · [Grounded FAQ example](docs/rag-example.json)
- [Verified live Gemini and LangSmith run](docs/live-verification.json) · [Interview walkthrough](docs/interview-guide.md)

## Quick start (no API key required)

Python 3.12 recommended. Use a virtual environment.
```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000. Click **Run 10-visit demo** or choose an individual scenario.
### Interactive voice call mode

**v1.2.0:** Mobile-first reviewer console with simplified overview, voice controls that compact during a call, a prominent appointment outcome, and collapsible agent audit/JSON. Select **Start voice demo** from the overview or **Voice call** in the navigation. The default mock visit is the AC visit V05, which matches the sample rescheduling utterance. The existing LangGraph decisions, safety checks, export evidence and all eight assignment cases are preserved.
Click **Voice call**, choose a mock visit and English or Hindi, and select **Start voice call**.
The browser reads the menu aloud (speech synthesis), listens for a spoken menu choice,
then asks for the appliance problem, landmark and requested slot. For example, say
“three” followed by “Problem AC not cooling landmark library four PM”. The response
is submitted to the same FastAPI/LangGraph workflow; the final decision is spoken aloud,
with live transcript, extraction JSON and agent audit. Click **Listen** to retry if needed,
or **Use text instead** and use the keypad and typing fallback.

Browser speech availability depends on the browser, installed voices, network and permission.
Use HTTPS or localhost for microphone access. Browser recognition may use its provider's online
speech service; use only the synthetic fixtures. Audio is not recorded or uploaded to our
FastAPI service. Each conversation is one independent mock run, not a live phone call or
production booking. The candidate reported completing a quick test on the separate mobile preview. The hosted application was independently tested through the browser with typed English and Hindi input; physical microphone/audio playback on this hosted version is still not independently verified.

**Mobile speech resilience (v1.1.1–v1.2.2):** A candidate-provided Android screenshot showed the transcript `AC note cooling Landmark library 4:00 PM` resulting in clarification. A narrow, appliance-scoped ASR homophone correction now recognizes this case while preserving the original transcript and logging the correction in the detail-agent audit. Android screenshots also exposed dotted meridiems (4:00 p.m., 4 p.m.) and the homophone “for PM”. These are normalized with auditable corrections. Incomplete details prompt up to two targeted retries: the same-session raw answers are supplied to the backend, which retains previously provided non-conflicting fields. A missing time can be answered with a spoken time alone or a slot button. Each attempt begins with the original synthetic schedule and is included in the evidence export. An ambiguous or unsupported time never inherits an old slot. A final unresolved call retains the booking for human review. v1.2.2 warms up microphone access from the Start tap without recording audio, distinguishes connecting from listening, reconnects up to twice after a silent/failed recognition, and offers a visible Speak now control that can interrupt TTS. Repeated identical spoken choices are accepted; ambiguous menu speech is reprompted, never guessed. The evidence includes client-side speech lifecycle diagnostics (no audio). The exact reported transcript and retry behavior pass local HTTP graph regression tests; live physical speech after this fix requires a new phone test.

**Voice regression evidence:** [controller results](docs/voice-verification.json) (18/18; simulated
DOM and Web Speech boundary, real API and LangGraph), [spoken menu tests](docs/voice-core-test-report.txt)
(20/20), and [Python tests](docs/pytest-report.txt) (43/43). Optional full Chromium smoke:
```bash
# With the app running on port 8099:
node tests/voice_controller.test.cjs
node --test tests/voice_core.test.cjs
# Optional, after installing Playwright and Chromium:
python tests/voice_browser_smoke.py
```
The Chromium smoke script is supplied for reviewers; this environment lacked a working browser binary.

The **Evaluation** view runs precisely the 8 required cases. API docs: http://127.0.0.1:8000/docs.

Offline mode uses transparent rules for predictable example behavior, not an LLM.
LangGraph and LangChain FAQ retrieval still run. The UI uses native HTML, CSS and JavaScript
served by FastAPI to keep the two-day assignment reproducible and eliminate a separate Node build.

## Hosted reviewer demo
The [live reviewer application](https://nexgenvoice-ai-demo.onrender.com) is deployed on Render and was verified on 29 December 2026. The repository includes [Render deployment configuration](render.yaml) for a free
FastAPI service. The hosted configuration sets `PUBLIC_DEMO=1` and disables external
Gemini, LangSmith and database credentials on startup. Only synthetic data is supported.
Public demo uses deterministic extraction with the genuine LangGraph graph; prior live
Gemini, database and LangSmith evidence remains separately documented. Free hosting can
cold-start after idle time.

The dashboard reports measured backend processing time and double-booking count. In the observed hosted smoke run, all 8/8 required scenarios passed, 10 conversations ran, 0 double bookings occurred, and backend processing took 101.84 ms. This is one measured run, not a latency SLA.
Export the latest full run or an individual voice conversation as JSON using the dashboard.
Speech recognition event sources in exported reports are browser-reported; they do not
constitute independent verification of a physical microphone recording.

## Optional Gemini + actual storage

Copy `.env.example` to `.env` (never commit secrets). Set `AI_MODE=gemini`, `GOOGLE_API_KEY` and a model available in your account. With Docker installed:

```bash
docker compose up --build
```
The Compose app uses PostgreSQL and MongoDB services. Start with `AI_MODE=offline` to reproduce the tests, then try Gemini extraction using your credentials. Error fallback is reported in the extraction mode. Browser voice mode requires microphone permission and browser speech support; no real phone call is placed.

For a local app with external DBs, inject the env file:
```bash
uvicorn app.main:app --env-file .env --host 127.0.0.1 --port 8000
```
If using `--env-file`, install `python-dotenv` if needed. Unset database URLs for the no-database mode.

## Assignment mapping

| Required deliverable | Implementation |
|---|---|
| 10 visits / 3 technicians / 4 waitlist | data/fixtures.json; Run 10-visit demo |
| Three agents + conditional routing | app/engine.py; actual LangGraph StateGraph |
| Hindi/English structured output | app/intelligence.py, app/models.py; optional Gemini via LangChain |
| RAG FAQ and price list | data/faq.json; LangChain BaseRetriever + source-id answers |
| Human handoff | Conditional graph node, operator queue on dashboard |
| PostgreSQL | db/schema.sql + app/storage.py; unique slot constraint |
| MongoDB | app/storage.py; transcript/extraction/logs docs |
| 8 tests and JSONL | tests/test_workflow.py, data/training_examples.jsonl |
| Integration design | docs/integration-design.pdf, docs/integration-design.md, docs/architecture.md |
| LangSmith traces | app/trace_demo.py; generate actual traces using your account |
| Demo video | 3-minute captioned video with actual app interaction and verified database/trace evidence supplied separately; docs/demo-script.md |

## Database rationale and demo

Use PostgreSQL for relational integrity and atomic run persistence. Customer IDs, original visits,
technicians, priority waiting list, responses and final reservations have explicit foreign keys.
The **UNIQUE(run_id, service_date, technician_id, slot)** constraint prevents double booking
within one isolated mock run. Production replaces run isolation with a shared booking domain and atomic transaction.

Query tomorrow's schedule by technician:
```bash
docker compose exec -T postgres psql -U nexgen -d nexgenvoice < db/demo.sql
```

MongoDB stores flexible nested transcripts and agent decisions. After a run, show one actual saved document and the human-review query:
```bash
docker compose exec mongodb mongosh nexgenvoice --eval 'db.agent_calls.findOne()'
docker compose exec mongodb mongosh nexgenvoice --eval 'db.agent_calls.find({handoff:true},{visit_id:1,status:1,reason:1}).toArray()'
```
Reproduce the integration smoke test with `docker compose exec app python -m app.verify_stores` (dedicated test databases only).

For actual output from the ten-call run, see [database-query-results.json](docs/database-query-results.json), including all ten SQL result rows, the uniqueness constraint, a MongoDB document, and six human-review records. Store status appears in the interface; a failed write is never labelled saved.
Note: mock simulation state is computed in memory and then persisted. Cross-store writes are not atomic; the proposed production design uses a transactional outbox and idempotent consumers.

## Generate real LangSmith traces

Use your own LangSmith project and API key, enable `LANGSMITH_TRACING=true`, set `LANGSMITH_ENDPOINT` to the API host for your account's region (this assignment workspace uses AWS US: `https://aws.api.smith.langchain.com`), and run:
```bash
docker compose exec app python -m app.trace_demo
```
or export those environment variables locally, then `python -m app.trace_demo`.
The script executes a real confirmation and a deliberately simulated provider timeout, flushes the traces, and reads back the actual trace URLs (exiting nonzero if verification fails).
The failure trace is intentionally labelled and is not a real outage. Open the project and copy
both actual LangSmith links. The required successful and deliberately failed traces were generated and verified in the candidate's private LangSmith workspace; share only the intended synthetic records.

### Manual live verification (GitHub Actions)

For the live check, create dedicated, temporary API keys in Google AI Studio and LangSmith.
Add them directly as repository Actions secrets `GOOGLE_API_KEY` and `LANGSMITH_API_KEY`.
Never add keys to the repository, chat, PRs or logs. Set the optional repository variable
`GEMINI_MODEL` to a model available in your account. Use a free-tier model if available. Set the optional repository variable `LANGSMITH_ENDPOINT` to your own LangSmith regional API hostname if it differs from AWS US.
Run **Actions → Live Gemini and LangSmith verification → Run workflow** from the default branch.
The workflow requires both real bilingual Gemini confirmations and both verified LangSmith
trace records. It fails on model fallback; a failed run is not evidence of success.
Public CI logs contain only verification status, never any private trace links or provider
exception messages. Retrieve the trace URLs inside your own LangSmith project; share only
the intended synthetic traces with the recruiter. Delete temporary repository secrets and
revoke temporary keys after verification.

For local verification, export the environment variables or load a private .env file into
your shell securely, then run `python -m app.live_verify` and
`python -m app.trace_demo --require-gemini`.


## Tests

```bash
python -m pytest -q
```
The eight mandatory scenarios and ten-customer simulation were tested locally in offline mode.
19 automated tests passed. The [successful live GitHub Actions run](https://github.com/Dhavalll18/NexGenVoice-AI/actions/runs/52395027988) also verified 2/2 bilingual Gemini extraction-and-confirmation cases and read back both required traces from LangSmith. See [live-verification.json](docs/live-verification.json) for the evidence. Test snapshot: docs/test-results.json. Browser interaction verified the 10-visit evaluation, slot conflict, schedule, handoffs and mobile overview. A mandatory slot conflict is handled without overwriting
an existing assignment. Waitlist offers are tentative, not falsely confirmed.

## Known scope and limitations

- Mock field-service system; no real calls, no external booking integration.
- Browser speech quality depends on platform. Text works independently.
- Offline parser covers representative structured Hindi/English and edge cases, not all possible natural-language utterances. Gemini credentials are needed for model-based extraction.
- PostgreSQL 16.16 and MongoDB 7.0.28 were tested on temporary local test databases. See docs/integration-verification.json for the combined database smoke test (both stores saved in the same 10-call run), plus docs/postgres-verification.json and docs/mongo-verification.json; run python -m app.verify_stores with configured test DBs for your own evidence.
- Real Gemini and LangSmith verification passed. The private traces can be shared selectively with the recruiter. LangSmith reported upcoming changes to legacy API endpoints; migrate before those endpoints retire. A three-minute captioned technical walkthrough is supplied separately. Candidate should review it and be ready to explain each component in the required interview.
- Before an interview, review the actual code, run it on your laptop and practice the explanation in docs/interview-guide.md.
