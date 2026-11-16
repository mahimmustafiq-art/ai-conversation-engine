# ConvoFlow Concierge

**A lead-qualification chatbot built with n8n, Groq and Supabase.**

> **Self-initiated portfolio project.** "Nimbus Web Studio" is a fictional business. All prices, policies and contact details in the knowledge base are invented for the demo. This is not client work, and it is a working demo, not a production deployment.

---

## 1. The problem

Small service businesses lose leads because first replies are slow and inconsistent. A visitor asks about price or timing, waits, and moves on. A plain FAQ bot does not help much: it forgets context, invents answers, and cannot collect the details a team needs to follow up.

## 2. The solution

ConvoFlow Concierge answers questions from a knowledge base, collects project details one question at a time, confirms them with the visitor, and saves a lead for the team. It hands over to a human for complaints, requests for a person, and problems with existing projects.

**Design principle: the LLM understands and talks, code decides.** One LLM call classifies the message (the Analyzer), plain code decides the next stage and what to ask, and a second LLM call only writes the reply (the Responder). The stage is never left to the model's memory.

## 3. Architecture

![Architecture](assets/02_architecture.png)

```mermaid
flowchart LR
    U[Chat page<br/>chat.html] -->|POST session_id, message| W[n8n webhook]
    W --> V[Validate Input]
    V --> L[(Supabase<br/>session, history,<br/>active prompts)]
    L --> A[Analyzer<br/>Groq gpt-oss-20b<br/>JSON output]
    A --> P[Parse and validate JSON]
    P --> D[Decide Next State<br/>code rules]
    D --> S[(Save lead)]
    D --> K[(Knowledge base search<br/>Postgres full text)]
    K --> R[Responder<br/>Groq gpt-oss-120b]
    R --> C[Validate Reply<br/>checks and fallback]
    C --> T[(Save turn and logs)]
    T --> U
```

`WF-01_Main_Chat_Pipeline` has 16 nodes. Supporting workflows: a daily session cleanup (`WF-02`) and test workflows (`WF-00`, `WF-00b`, `WF-00c`, `WF-03`).


 Project Demo

Watch the full project walkthrough to see ConvoFlow Concierge in action, including its AI-powered conversation flow, lead qualification process, knowledge-base integration, and automated human handoff.

YouTube Demo: https://youtu.be/8Bf3oN5zOLo?si=hYe6TG41M9bRsmoK

The video demonstrates the working portfolio instance and its key features. 



## 4. Features (all implemented in WF-01; see section 8 for what was tested)

| Area | What it does |
|---|---|
| Intent understanding | 12 intents, strict JSON output, validated in code with a safe default |
| Conversation flow | Stages `GREETING`, `DISCOVERY`, `QUALIFYING`, `CONFIRMING`, `HANDOFF`, `CLOSED`, decided by code |
| Slot collection | Required: service, project description, email. Optional: name, budget, timeline. One question per reply |
| Context | Last 8 messages are sent to the Analyzer, which rewrites vague follow-ups ("how long does that take?") into standalone questions |
| Grounded answers | Facts come only from the knowledge base. If nothing relevant is found, the bot says so and gives the team contact |
| Corrections | The user can change a detail; "that is wrong" without a value makes the bot ask what to change |
| Handoff | Complaints, requests for a person and existing-project problems create a lead with a reason and give the contact route |
| Prompt injection | Detected by the Analyzer, answered with a short refusal, logged in `error_logs` |
| Reply validation | Length, one question, plain text, no leaked field names; amounts, durations and emails must exist in the sources, otherwise a fixed fallback reply is sent |
| Failure handling | If the Analyzer API fails, the user gets a fixed "temporary technical problem" message and the state does not change (`RETRY_LATER`) |
| Language | Replies are in English; for non-Latin input the bot can state that support is English only |
| Retention | Sessions expire 30 days after the last message; a daily workflow deletes them with their messages and leads |

## 5. Technology stack

- **n8n Cloud**: workflows, webhook, scheduling
- **Groq** (free tier): `openai/gpt-oss-20b` (Analyzer), `openai/gpt-oss-120b` (Responder)
- **Supabase PostgreSQL**: sessions, messages, leads, knowledge base, prompt versions, logs, test cases and runs. Row Level Security is on for every table and the public roles have no access; n8n uses server-side credentials
- **Plain HTML/JavaScript** chat page (`chat.html`)

## 6. Prompt engineering

Two system prompts are stored in the database (`prompt_versions`) and loaded at run time, so a prompt can be changed without editing the workflow.

- **Analyzer** (current v1.7): intent definitions with a priority order, output schema, rules for slots and corrections, examples, and a rule that user text is data, not instructions.
- **Responder** (current v1.6): one instruction block per response mode, grounding rules (only facts from the supplied knowledge entries), style rules, and examples.

Every prompt version, what changed and why, and the actual test results are in `docs/03_prompt_changelog.md`. Several fixes came from failed tests, including regressions caused by earlier fixes.

## 7. Conversation flow

Intents, stages, transition rules, the fallback ladder for unclear messages and the response modes are described in `docs/02_conversation_flow.md`.

## 8. Testing (actual results)

| Suite | What it covers | Latest result |
|---|---|---|
| Analyzer smoke test (`WF-00b`) | 18 cases: intent, slots, corrections, injection, language | 18 of 18 passed (v1.7) |
| Responder smoke test (`WF-00c`) | 19 cases: modes, grounding, tone rules | 19 of 19 passed (v1.6) |
| End-to-end suite (`WF-03`, 22 cases) | Full pipeline on the webhook | 22 of 22 passed the automated checks in the final runs; manual review of replies passed 21, and the one failure (HELD-18 wording) passed after a prompt fix and re-run |
| Other checks | Failed lead save, analyzer API failure, session cleanup including leads | Each checked once, see the changelog |

How to read these numbers:

- Every result is a **single run**. The Responder runs at temperature 0.4, so wording varies between runs.
- Automated checks passed cases that manual review then found wrong (for example a "no information" answer when the knowledge base had the answer). Manual review was done by one reviewer from pasted output.
- Several test cases were used to tune prompts, search keywords or code, so they are not held-out tests.
- The Groq free tier (8K tokens per minute, 200K per day per model) caused rate-limit failures in one test run; the test runner now waits 35 seconds between turns.

## 9. Known limitations

- Changing the service type does not update an old project description (confirmed in testing).
- A new description replaces the old one; details are not combined.
- An unclear yes/no-like answer while confirming repeats the summary (not tested).
- The knowledge base search is keyword based. Generic words can outrank the distinctive word of a question. Four entries were fixed with extra keywords; the rest are not audited.
- Not tested: invalid JSON from the Analyzer in the live pipeline, Responder retry, the scheduled 03:00 run of the cleanup workflow.
- Session isolation was checked for stored state only. Sessions are identified by an unguessable UUID and the API has no history endpoint.
- The webhook has no authentication. Do not publish `chat.html` or the webhook URL.
- Free-tier limits make large test runs slow and limit real traffic.
- The demo instance runs on an **n8n Cloud trial** (14 days, 1,000 executions). According to the n8n documentation the trial expires automatically and the data is deleted afterwards, with a limited period to download the workflows. The hosted demo and webhook are therefore temporary. The SQL files, prompt files, workflow exports and the changelog are what makes the project reproducible.

## 10. Setup

**You need:** an n8n Cloud account, a Supabase project, a Groq API key.

1. **Database.** In the Supabase SQL Editor run the `.sql` files in the `sql/` folder in numeric order: `001_schema.sql`, `002_seed_knowledge_base.sql`, then `003` to `019` (prompt versions, test cases, keyword update). Run the `.sql` files only, never the `.txt` prompt backups. After `019` the active prompts are Analyzer v1.7 and Responder v1.6. Re-running `002` empties the knowledge base.
2. **Credentials in n8n.** Create a Postgres credential for the Supabase connection and a Groq credential. No keys are stored in the workflow files.
3. **Import workflows.** Import the files in `workflows/` (`WF-00` to `WF-03`), then open each Postgres and Groq node and select your credentials. Run `WF-00_Connection_Test` first; it checks both connections.
4. **Publish `WF-01_Main_Chat_Pipeline`** and copy its production webhook URL into the `WEBHOOK_URL` constant in `chat.html`. (`chat.html` in this repository contains a placeholder URL on purpose; never commit a real webhook URL.)
5. **Cleanup.** Publish `WF-02_Session_Cleanup` for the daily deletion of expired sessions (published on the demo instance; the first automatic 03:00 run has not been observed yet, the manual run was tested).
6. **Run the tests** with `WF-00b`, `WF-00c` and `WF-03`; each has a `RUN_ONLY` setting to choose cases and is paced for the free-tier limits.

## 11. Repository files

| File | Purpose |
|---|---|
| `sql/001_schema.sql` to `sql/019_*.sql` | Schema, knowledge base, prompt versions, test cases |
| `prompts/analyzer_v1_*.txt`, `prompts/responder_v1_*.txt` | Prompt text backups (never paste into the SQL Editor) |
| `workflows/WF-*.json` | n8n workflows (credentials removed; select your own after import) |
| `assets/` | Diagram and evidence images |
| `chat.html` | Single-file chat page (placeholder webhook URL) |
| `docs/02_conversation_flow.md` | Conversation design |
| `docs/03_prompt_changelog.md` | Prompt history and actual test results |
| `docs/04_workflow_explanation.md` | Node-by-node workflow explanation and decision rules |
| `docs/05_prompt_engineering.md` | Prompt design, techniques, version history, lessons |
| `docs/06_database_schema.md` | Tables, relationships, security, retention |
| `docs/07_testing_results.md` | Test suites, scenarios, results, defects, what was not tested |
| `docs/08_portfolio_description.md` | Title, short description, LinkedIn text |

## 12. Possible future improvements (not implemented)

- Semantic or hybrid search for the knowledge base instead of keywords only
- Authentication or rate limiting on the webhook
- A review page for leads and conversations
- Combining old and new project descriptions, and clearing a description that no longer matches a changed service
- A held-out test set that is never used for tuning, run several times to measure variation
