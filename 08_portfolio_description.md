# Portfolio Description

> **Self-initiated portfolio project.** Not client work. "Nimbus Web Studio" is a fictional business and every price, policy and contact detail in the demo is invented. The system is a working demo, not a production deployment, and it has no real users or business results.

## Project title

**ConvoFlow Concierge: An AI Lead-Qualification Chatbot with Controlled Conversation Flow (n8n, Groq, Supabase)**

## Short description (Upwork project summary)

A conversational assistant for a small web studio. It answers questions from a knowledge base without inventing facts, collects project details one question at a time, confirms them with the visitor, and saves a lead for the team. Complaints and requests for a person are handed over to a human. An LLM classifies each message, plain code decides the next step, and a second LLM call only writes the reply. Built as a capstone to show prompt engineering, conversation design, error handling and testing, with documented test evidence including the defects that were found and fixed.

## LinkedIn post version

I built a lead-qualification chatbot as a self-initiated portfolio project (fictional studio, demo only).

The part I learned most from: the LLM understands and talks, but code decides. One call classifies the message into one of 12 intents as strict JSON. Plain code picks the stage, the next question and when to hand off. A second call only writes the reply, from knowledge-base entries, and a validator checks it before it is sent.

Testing was the real work. I ran 18 analyzer cases, 19 responder cases and 22 end-to-end cases, and I recorded the failures too: a prompt fix that broke a case that had passed, automated checks that passed wrong answers until I read the replies, and a rate limit that showed users a confusing question until I added a proper error path.

Stack: n8n, Groq (gpt-oss models), Supabase PostgreSQL. Everything is documented, including known limitations.

## Problem and solution in four lines

- **Problem:** slow, inconsistent first replies lose leads; simple FAQ bots forget context and invent answers.
- **Solution:** a staged conversation with code-controlled decisions, grounded answers and a human handoff.
- **What it collects:** service needed, project description, email (required); name, budget, timeline (optional).
- **What it will not do:** invent prices or policies, confirm bookings, or follow instructions hidden in user messages.

## Key capabilities (implemented)

- 12-intent understanding with schema-validated JSON output and a safe default
- Context-aware follow-ups (a vague "how long does that take?" becomes a standalone question)
- Answers grounded in a knowledge base, with a clear "I don't have that information" path
- Slot collection with corrections, confirmation summary and lead saving
- Handoff for complaints, requests for a person and problems with existing projects
- Prompt-injection handling with logging
- Reply validation (length, one question, no leaked internals, numbers and emails must exist in the sources) with fixed fallback replies
- Failure path when the LLM API fails, so users get an honest message instead of a confusing question
- Session memory in Supabase with 30-day retention and automatic cleanup
- Versioned prompts stored in the database

## What this project demonstrates

| Skill | Evidence in the project |
|---|---|
| System prompt engineering | Two structured prompt roles (Analyzer and Responder), with historical version information summarized in the project notes; prompt source files and the original changelog are not included here |
| Conversation flow design | Stages, transition rules and fallback ladder (`02_conversation_flow.md`) |
| Workflow engineering | 16-node n8n pipeline plus cleanup and test workflows (`04_workflow_explanation.md`) |
| Data design and security | Documented database architecture, access-control and retention design; SQL and schema exports are not included for independent verification |
| Testing and honesty about results | Three test suites, recorded defects, listed limitations (`07_testing_results.md`) |

## Business value (what it is designed for, not measured)

For a small service business, a bot like this could give every visitor an immediate, consistent first reply, hand the team structured leads instead of free-text messages, and keep humans for the cases that need them. This project has not been used with real visitors, so no conversion, time-saving or cost figures are claimed.

## Technology

n8n Cloud, Groq (`openai/gpt-oss-20b` for analysis, `openai/gpt-oss-120b` for replies), Supabase PostgreSQL with full-text search, a single-file HTML chat page.

## Honest status and limitations

- The original demo used a time-limited n8n Cloud trial. Current hosting availability has not been verified; this repository does not include workflow exports or SQL implementation files.
- All test results are single runs reviewed by one reviewer; several cases were used for tuning and are not held-out.
- The knowledge-base search is keyword based; the webhook has no authentication.
- Full list: `README.md`, section 10.

## Suggested Loom title (the script is written after documentation and screenshots are final)

**"ConvoFlow Concierge: Building a Reliable AI Lead-Qualification Chatbot with n8n, Groq and Supabase (Portfolio Project)"**
