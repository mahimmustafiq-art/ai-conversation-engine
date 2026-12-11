# Workflow Explanation

> Self-initiated portfolio project. "Nimbus Web Studio" is a fictional business.
> This document describes the original n8n workflow architecture and behavior based on the project records. The workflow JSON exports are not included in this repository, so the workflows cannot be independently inspected or imported from these files. Historical test evidence is in `07_testing_results.md`.

## 1. Workflows in the project

| Workflow | Purpose | Trigger |
|---|---|---|
| `WF-01_Main_Chat_Pipeline` | The chatbot: receives a message, analyzes it, decides, answers, stores the turn | Webhook `POST /webhook/convoflow-chat` |
| `WF-02_Session_Cleanup` | Deletes expired sessions (messages and leads go with them) | Daily 03:00 and manual |
| `WF-03_Test_Runner` | Runs the 22 end-to-end test cases against the WF-01 webhook and stores results in `test_runs` | Manual |
| `WF-00_Connection_Test` | Checks that n8n reaches Supabase and Groq | Manual |
| `WF-00b_Analyzer_Smoke_Test` | 18 Analyzer cases against the active Analyzer prompt | Manual |
| `WF-00c_Responder_Smoke_Test` | 19 Responder cases against the active Responder prompt | Manual |

## 2. Request and response contract of WF-01

Request body: `{ "session_id": "<uuid, optional>", "message": "<text, 1 to 1000 characters>" }`

Response body: `{ "session_id", "reply", "stage", "status", "is_fallback" }`

An invalid message (empty, or longer than 1000 characters) returns HTTP 400 with `{ "error": "..." }`. A missing or invalid `session_id` is replaced by a new UUID, which is returned so the client can keep using it.

## 3. WF-01 step by step (16 nodes)

```
Receive Chat Message -> Validate Input -> Is Input Valid --(invalid)--> Respond Input Error (400)
                                              |
                                           (valid)
                                              v
Load Session And Prompts -> Build Analyzer Request -> Call Groq Analyzer -> Parse Analyzer Output
 -> Decide Next State -> Save Lead -> Search Knowledge Base -> Build Responder Request
 -> Call Groq Responder -> Validate Reply -> Save Turn -> Send Reply
```

| # | Node | What it does |
|---|---|---|
| 1 | Receive Chat Message | Webhook, answers through the `Send Reply` node |
| 2 | Validate Input | Removes control characters, trims, checks length (max 1000), checks that `session_id` is a UUID v4, creates one otherwise, records the start time |
| 3 | Is Input Valid | Sends invalid input to `Respond Input Error` (HTTP 400) |
| 4 | Load Session And Prompts | One SQL statement: creates the session if new, or refreshes `last_active_at` and extends `expires_at` by 30 days; returns stage, status, `lead_state`, counters, the last 8 messages, and the **active** Analyzer and Responder prompts |
| 5 | Build Analyzer Request | Builds the Analyzer input: current stage, known slots, a description of the pending question, recent history (each message cut to 500 characters), the new message. Model `openai/gpt-oss-20b`, `reasoning_effort` low, 700 completion tokens |
| 6 | Call Groq Analyzer | HTTP request to Groq, JSON mode, temperature 0, 2 tries with 3 seconds between them, errors do not stop the workflow |
| 7 | Parse Analyzer Output | Parses and validates the JSON (intent list, categories, slot names, service types, confidence range). On any failure it returns a safe default (`intent: unclear`, confidence 0) with `analyzer_fallback: true` and the reason |
| 8 | Decide Next State | Code. Applies the transition rules (section 4) and returns the response mode, new stage and status, slots, `lead_state`, whether to save a lead, whether to search the knowledge base, and log events |
| 9 | Save Lead | Inserts or updates the lead (one per session) only when `save_lead` is true; existing values are kept when the new value is empty |
| 10 | Search Knowledge Base | Full-text search (section 5), plus "forced" entries such as the contact entry |
| 11 | Build Responder Request | Chooses the final mode (see below), keeps at most two relevant entries plus the contact or language entry, builds the directive block, and the Responder input |
| 12 | Call Groq Responder | Model `openai/gpt-oss-120b`, temperature 0.4, 2 tries with 3 seconds between them |
| 13 | Validate Reply | Checks the reply (section 6); on failure sends a fixed reply for the mode and logs it |
| 14 | Save Turn | One SQL statement: inserts the user and assistant messages, updates the session (stage, status, `lead_state`, counters), inserts log events into `error_logs` |
| 15 | Send Reply | Returns the response JSON |
| 16 | Respond Input Error | Returns HTTP 400 for invalid input |

**Adjustments in `Build Responder Request`:**

- `ANSWER_FAQ` without any relevant knowledge entry becomes `NO_ANSWER`.
- `LEAD_SAVED` is only kept if `Save Lead` returned a saved count of at least 1. Otherwise the mode becomes `ESCALATE`, the stage is reverted, and a log event `lead save failed` is written. The bot never claims a save that did not happen.
- `RETRY_LATER` (Analyzer failed): the Responder request is reduced to a tiny call because `Validate Reply` sends a fixed message.

## 4. Decision rules in `Decide Next State`

The LLM only classifies. Code decides. The rules run in this order:

| Order | Condition | Result |
|---|---|---|
| 0 | The Analyzer call failed | Mode `RETRY_LATER`. Stage, slots and `clarification_count` stay unchanged. The reply is a fixed "temporary technical problem, please send it again" message |
| 1 | `injection_suspected` | Mode `DECLINE_INJECTION`, stage unchanged, log event `prompt_injection_suspected` |
| 2 | `needs_handoff`, or intent `complaint_escalation`, `human_request`, `support_issue` | Stage `HANDOFF`, status `handoff`, mode `ESCALATE`, lead saved with a handoff reason, contact entry attached |
| 3 | Intent `unclear` or confidence below 0.5 | Fallback ladder: level 1 one clarifying question, level 2 options, level 3 suggests emailing the team with the contact entry attached. `clarification_count` increases |
| 4 | Intent `faq` | Mode `ANSWER_FAQ`, knowledge base search. Stage unchanged. In `QUALIFYING` the reply returns to the pending question |
| 5 | In `CONFIRMING`: user confirms with no change | Stage `HANDOFF`, mode `LEAD_SAVED`, lead saved |
| 6 | In `CONFIRMING`: "no" or a correction | If a value changed: update it and show the summary again. If nothing changed: mode `ASK_CORRECTION` (ask which detail to change) |
| 7 | `project_inquiry` or `book_consultation` | Merge slots, then ask the next missing slot or show the summary |
| 8 | `provide_info` | In `HANDOFF` with an email: update the lead (`LEAD_SAVED`). Otherwise merge slots. Without any usable content: clarify |
| 9 | `farewell`, `out_of_scope`, `greeting` | Mode `FAREWELL` (stage `CLOSED` if a lead exists), `REDIRECT_OFF_TOPIC`, `GREETING` |

Any clearly understood message resets `clarification_count` to 0.

**Slots.** Required: `service_type`, `project_description`, `email`. Optional: `name`, `budget_range`, `timeline`. The next question follows a fixed order. A `project_description` that only repeats a service name ("online store") is ignored by a code guard, so the bot still asks for a real description. The service type is shown to the model with a friendly label (for example "online store").

**Non-Latin input.** If the message contains non-Latin letters, the entry "What languages do you support?" is attached so the Responder can say that support is English only.

## 5. Knowledge base search

Implemented in SQL inside `Search Knowledge Base`:

1. The Analyzer's `standalone_message` (always English) is the query. It is first tried as an AND query; if that finds nothing, an OR query is used with a minimum rank of 0.01.
2. The predicted `kb_category` is a **boost** of 0.1, not a filter.
3. The top three hits are returned; `Build Responder Request` keeps two of them.
4. "Forced" entries (contact, working hours, language) are added by code for specific modes.

Known weakness: the search is keyword based. Generic words can outrank the distinctive word of a question, and a wrong predicted category can push the right entry out. Four entries were fixed with extra keywords. See `07_testing_results.md`.

## 6. Reply validation

`Validate Reply` rejects a reply and sends a fixed reply for the mode when:

- it is empty or the API call failed,
- it is too long (90 words, 130 for the confirmation summary),
- it contains more than one question mark, headings, code blocks or JSON,
- it contains an internal field name (`directive`, `response_mode`, and similar),
- it claims an action (saved, booked, scheduled) outside `LEAD_SAVED`,
- it contains a dollar amount, a duration or an email address that does not appear in the knowledge entries, the recent history, the user message or the known slots.

Fallbacks are logged in `error_logs` (`reply fallback used`) and the response carries `is_fallback: true`.

## 7. Memory and retention

- **Session memory:** the stage, slots and counters are stored in `sessions`, the conversation in `messages`. The Analyzer and Responder see the last 8 messages.
- **Session isolation:** every request is keyed by the session UUID. The API has no endpoint that returns history; the UUID is unguessable.
- **Retention:** `expires_at` is 30 days after the last message. `WF-02` deletes expired sessions; messages and leads are deleted with them (cascade). The `error_logs` table has no foreign key, so logs survive the cleanup.
- **Sensitive data:** the bot asks only for the slots above and tells users not to share passwords or card details. The message text is stored as sent.

## 8. Credentials and configuration

| Where | What |
|---|---|
| n8n credential "Postgres" | Used by every Postgres node (Supabase connection) |
| n8n credential "Groq" | Used by `Call Groq Analyzer`, `Call Groq Responder` and the smoke tests |
| `chat.html` | `WEBHOOK_URL` contains a placeholder; configure it privately with a valid webhook URL before testing |
| `WF-03` | `RUN_ONLY` list in `Build Run Plan`; spacing between turns in `Call Chat Webhook` (35 seconds) |

No API key is stored in a workflow file. The webhook itself has no authentication.

## 9. Error handling summary

| Failure | Behavior |
|---|---|
| Invalid input | HTTP 400, no session work |
| Analyzer API failure or invalid JSON | Safe default; API failure gives mode `RETRY_LATER` (fixed message, state unchanged), logged as `analyzer fallback used` |
| Responder failure or invalid reply | Fixed reply for the mode, logged |
| Lead could not be saved | The bot says so and gives the team contact, stage is reverted, logged as `lead save failed` |
| `Save Lead`, `Search Knowledge Base` or `Save Turn` fails | These nodes continue on error, so the workflow still answers; the failure is only visible in the n8n execution (not tested). `Save Lead` is checked through its saved count, see section 3 |
| `Load Session And Prompts` fails | The node has no error output, so the request fails (not tested) |
