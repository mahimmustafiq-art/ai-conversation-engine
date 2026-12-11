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

![Architecture](02_architecture.png)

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


 ## 4. Project Demo

Watch the full project walkthrough to see ConvoFlow Concierge in action, including its AI-powered conversation flow, lead qualification process, knowledge-base integration, and automated human handoff.

YouTube Demo: https://youtu.be/8Bf3oN5zOLo?si=hYe6TG41M9bRsmoK

The video is historical evidence of the portfolio demo. The current hosted instance and webhook availability have not been verified.



## 5. Features (all implemented in WF-01; see section 8 for what was tested)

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

## 6. Technology stack

- **n8n Cloud**: workflows, webhook, scheduling
- **Groq** (free tier): `openai/gpt-oss-20b` (Analyzer), `openai/gpt-oss-120b` (Responder)
- **Supabase PostgreSQL**: designed to store sessions, messages, leads, knowledge base, prompt versions, logs, test cases and runs. The original project records describe Row Level Security and server-side credentials, but the schema and SQL implementation are not included here, so these settings cannot be independently verified from this repository.
- **Plain HTML/JavaScript** chat page (`chat.html`)

## 7. Prompt engineering

The original design stored two system prompts in the database (`prompt_versions`) and loaded them at run time. The database implementation is not included in this repository, so this behavior cannot be independently verified from the available files.

- **Analyzer** (current v1.7): intent definitions with a priority order, output schema, rules for slots and corrections, examples, and a rule that user text is data, not instructions.
- **Responder** (current v1.6): one instruction block per response mode, grounding rules (only facts from the supplied knowledge entries), style rules, and examples.

The original project used versioned Analyzer and Responder prompts stored in Supabase. The prompt source files and prompt changelog are not included in this repository, so their full history cannot be independently reviewed here. Historical test results and known defects are summarized in `07_testing_results.md`.

## 8. Conversation flow

Intents, stages, transition rules, the fallback ladder for unclear messages and the response modes are described in `02_conversation_flow.md`.

## 9. Historical testing results

| Suite | What it covers | Latest result |
|---|---|---|
| Analyzer smoke test (`WF-00b`) | 18 cases: intent, slots, corrections, injection, language | 18 of 18 passed (v1.7) |
| Responder smoke test (`WF-00c`) | 19 cases: modes, grounding, tone rules | 19 of 19 passed (v1.6) |
| End-to-end suite (`WF-03`, 22 cases) | Full pipeline on the webhook | Historical final record: 22 of 22 passed automated checks and 22 of 22 passed manual review after the HELD-18 wording fix and re-run |
| Other checks | Failed lead save, analyzer API failure, session cleanup including leads | Each checked once; see 07_testing_results.md |

How to read these numbers:

- Every result is a **single run**. The Responder runs at temperature 0.4, so wording varies between runs.
- Automated checks passed cases that manual review then found wrong (for example a "no information" answer when the knowledge base had the answer). Manual review was done by one reviewer from pasted output.
- Several test cases were used to tune prompts, search keywords or code, so they are not held-out tests.
- The Groq free tier (8K tokens per minute, 200K per day per model) caused rate-limit failures in one test run; the test runner now waits 35 seconds between turns.

## 10. Known limitations

- Changing the service type does not update an old project description (confirmed in testing).
- A new description replaces the old one; details are not combined.
- An unclear yes/no-like answer while confirming repeats the summary (not tested).
- The knowledge base search is keyword based. Generic words can outrank the distinctive word of a question. Four entries were fixed with extra keywords; the rest are not audited.
- Not tested: invalid JSON from the Analyzer in the live pipeline, Responder retry, the scheduled 03:00 run of the cleanup workflow.
- Session isolation was checked for stored state only. Sessions are identified by an unguessable UUID and the API has no history endpoint.
- The webhook has no authentication. Do not publish `chat.html` or the webhook URL.
- Free-tier limits make large test runs slow and limit real traffic.
- The original demo used an n8n Cloud trial. Its current availability has not been verified. This repository does not include the n8n workflow exports, SQL implementation, prompt source files, database schema export or prompt changelog. As a result, the repository documents the project but is not sufficient by itself to recreate the complete running system.


## 11. Possible future improvements (not implemented)

- Semantic or hybrid search for the knowledge base instead of keywords only
- Authentication or rate limiting on the webhook
- A review page for leads and conversations
- Combining old and new project descriptions, and clearing a description that no longer matches a changed service
- A held-out test set that is never used for tuning, run several times to measure variation
