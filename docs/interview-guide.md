# 20-minute interview revision (Hinglish)

1. **Why LangGraph?** Three agents ko explicit state and conditional routing se connect karte hain. Har node ka responsibility separate; wrong input aur urgent cases ka deterministic routing.
2. **What is DTMF?** Phone keypad response (1/2/3). Browser voice aur keypad simulation hai; initial and effective retry key retained separately.
3. **Why not let LLM book the appointment?** LLM hallucinate kar sakta hai. Model only extracts details; Python rules schedule and check conflicts.
4. **RAG?** User question query → LangChain retriever → authored FAQ document → answer and source ID. No match → human, no fake estimate.
5. **Why PostgreSQL?** Customers, visits, technician slots have relationships and uniqueness constraints. Transaction protects consistent snapshot. Production needs a global live booking uniqueness constraint and atomic write.
6. **Why MongoDB?** Transcript turns, extracted fields and decision logs are nested JSON and variable length.
7. **How are conflicts handled?** Existing schedule reserves original visit. Check exact candidate slot for all technicians; if none available retain reservation and return alternatives.
8. **What happens on cancellation?** Release original slot, offer it to highest-priority matching waiting request; offer is pending confirmation, not a confirmed visit.
9. **What if a customer says do not call?** Deterministic opt-out takes priority, add to consent suppression set, reserve for human review. Persist customer consent in PostgreSQL.
10. **What if a burning smell is reported?** Urgent manual escalation. No repair diagnosis or unsafe DIY instructions.
11. **How do you use LangSmith?** Actual traces need key and tracing enabled. Run successful confirmation and intentional timeout example; inspect nodes, inputs, output and errors.
12. **Why offline mode?** Reproducible tests without API expenses. With valid Gemini credentials the LangChain structured-output extractor is used. On model error fallback explicitly labelled.
13. **What is simulated?** Mock customers, call text, schedule, no real telephony. Provider integration is documentation only. Browser speech mode supports speech recognition and synthesis, with text fallback. It does not dial a real phone number.
14. **Production improvements?** Signed webhooks, per-event idempotency, atomic PostgreSQL slots, retries, queue/outbox, PII retention/redaction, performance monitoring, consent suppression outside a run.
15. **What testing did you do?** Show actual test output, eight mandated scenarios and two happy-path confirmations; never claim tests which you didn't run.

16. **Voice pipeline?** Browser Speech Recognition → raw transcript → conservative menu parsing → LangGraph agents → actual decision → browser Speech Synthesis. Physical mic capability/permission matters. For production PSTN calls, integrate a telephony provider with signed webhooks, consent, and streaming audio.
