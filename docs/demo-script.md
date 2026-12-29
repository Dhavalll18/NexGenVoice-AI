# Three-minute demo checklist and narration

The updated 180-second captioned MP4 begins with the new voice-mode flow and actual controller-to-API regression results (25 seconds), then replays the earlier verified browser interaction, database readback and trace summaries at a modestly increased speed. The new opening is explanatory, not a physical microphone recording. The table below is a suggested fresh live recording, not an exact timestamp index of the edited MP4. No voice has been fabricated for the candidate. You may record your own narration while following this script; no paid telephony is needed.

| Time | On-screen action | Suggested explanation |
|---|---|---|
| 0:00–0:20 | Open dashboard | “NexGenVoice AI automates repair visit confirmation with three LangGraph agents. This demo uses mock customers only.” |
| 0:20–0:45 | Run 10-visit demo | “The fixture has ten visits, three technicians and four waiting requests. We evaluate all eight required cases plus two normal confirmations.” |
| 0:45–1:15 | Show evaluation results and schedule | “Invalid keys and no answer preserve reservations. A cancellation releases a slot; an eligible waiting customer receives a pending offer. The scheduler never double-books.” |
| 1:15–1:45 | Simulate slot conflict and Hindi example | “The detail agent extracts structured JSON. A full requested slot causes a human clarification with free alternatives; an unclear message never creates a booking.” |
| 1:45–2:10 | Select case 6 or 7 | “Hazards and unknown prices go to a human; FAQ answers carry an authored source. Opt-out prevents automated contact and is recorded.” |
| 2:10–2:35 | Show DB query results | “Relational reservations and consent are in PostgreSQL, while transcripts and decision logs are in MongoDB. The uniqueness constraint prevents double-booking within a simulation.” |
| 2:35–3:00 | Open actual LangSmith traces and docs | “This is the successful confirmation trace, and this intentional transport failure shows observability. Here is the proposed booking integration.” |

If databases or traces are not configured, say that openly and finish those checks before submitting.
Do not claim live calls or actual provider integration.

For a fresh live voice demo, open Voice call, choose V01 and English, click Start voice call, say “three,” and then “Problem AC not cooling landmark library four PM.” Review the returned rescheduled result and replay the reply. Try Hindi on V09: “एक” and “समस्या पानी लीक लैंडमार्क पार्क दो बजे”. If microphone access fails, switch to text simulation rather than representing simulated speech as real hardware evidence.
