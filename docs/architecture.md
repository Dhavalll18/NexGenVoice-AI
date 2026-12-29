# NexGenVoice AI — architecture

```mermaid
flowchart TD
  A[Browser speech / mock keypad / Hindi-English text] --> B[Calling agent: capture every raw key and no-answer]
  B --> C{Response needs details?}
  C -- Confirm, reschedule, or free text --> D[Detail agent: Pydantic structured output]
  D --> E[LangChain FAQ retriever]
  E --> F[Decision agent: deterministic reservation rules]
  C -- Cancel, no answer, invalid --> F
  F --> G{Escalation required?}
  G -- Yes --> H[Human handoff queue]
  G -- No --> I[Final schedule and waitlist offer]
  H --> J[Return response and reason]
  I --> J
  J --> K[(PostgreSQL relational state)]
  J --> L[(MongoDB transcript and decision logs)]
  B -. trace .-> M[LangSmith]
  D -. trace .-> M
  F -. trace .-> M
```

The compiled LangGraph connects the three agents with typed state and conditional edges.
An isolated scheduling context holds 10 bookings, 3 technicians and 4 waiting customers.
The model may extract details; it never writes the schedule. The deterministic decision
agent validates exact time, completeness, urgency, and consent before mutating the schedule.
The persistence layer stores the result under one simulation UUID. PostgreSQL additionally
enforces a unique technician, service date, and slot **within that run**. Real booking systems
must enforce uniqueness across live requests rather than per simulation.

The RAG path uses a small LangChain lexical retriever over authored Document objects.
Answers are copied from the matched FAQ with source ID. An unmatched total repair cost
is escalated instead of guessed. Use embeddings and reranking for a much larger corpus.

The browser voice controller reads the menu and follow-up prompt using speech synthesis,
recognizes one spoken turn at a time, preserves the original spoken choice and sends only
transcribed text to FastAPI. Speech output uses the graph’s actual result. Microphone
permissions or speech-service failure fall back to explicit typed/keypad input. No phone
number is dialed and no audio is recorded by the app.
