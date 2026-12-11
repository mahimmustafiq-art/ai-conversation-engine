# Testing Scenarios and Results

> Self-initiated portfolio project. "Nimbus Web Studio" is a fictional business.
> These are historical results recorded from the original project runs; they have not been rerun as part of this repository upgrade. The original prompt changelog is not included in this repository.

## 1. How to read these results

- Every result is a **single run**. The Responder runs at temperature 0.4, so wording changes between runs.
- "Automated" means the checks written in the test workflows. "Manual" means one reviewer (Claude) reading the pasted replies. Automated checks passed replies that were wrong when read, so the manual result is the stricter one.
- Several cases were used to change prompts, search keywords or code. They are not held-out tests.
- The Groq free tier (8K tokens per minute, 200K per day per model) limits how fast tests can run.

## 2. Test suites

| Suite | Workflow | Cases | What it checks |
|---|---|---|---|
| Analyzer smoke test | `WF-00b` | 18 | JSON validity and schema, intent, slots, corrections, confirmations, injection, language, category |
| Responder smoke test | `WF-00c` | 19 | One reply per response mode: length, one question, plain text, no leaked field names, numbers and emails grounded in the knowledge entries, scenario-specific wording rules |
| End-to-end suite | `WF-03` | 22 | The full pipeline on the webhook, each case in a fresh session; results are saved in `test_runs` |

## 3. Latest results

| Suite | Latest result | Prompt versions |
|---|---|---|
| Analyzer smoke test | 18 of 18 passed | Analyzer v1.7 |
| Responder smoke test | 19 of 19 passed | Responder v1.6 |
| End-to-end suite, final runs | 22 of 22 passed the automated checks; manual review 22 pass in the final record (HELD-18 failed manual review in the first final run and passed after Responder v1.6 and a re-run) | Analyzer v1.7, Responder v1.5 (v1.6 for the HELD-18 re-run) |

In the database, `test_runs` for the final runs shows `manual_review` pass 22 and fail 1 (the fail is the earlier HELD-18 run, kept as history).

## 4. End-to-end scenarios (22 cases)

| ID | Scenario | Expected intent | Final automated | Manual review notes |
|---|---|---|---|---|
| HELD-01 | Services overview | faq | pass | Correct list |
| HELD-02 | Maintenance price, different wording | faq | pass | "$75 per month" |
| HELD-03 | Payment terms | faq | pass | Correct |
| HELD-04 | Ownership after completion | faq | pass | Wrong earlier ("no information"), correct after the keyword fix |
| HELD-05 | Follow-up needs the previous turn | faq | pass | Uses context; lists all three timelines, accurate but long |
| HELD-06 | Data handling | faq | pass | Correct, mentions deletion |
| HELD-07 | Android app (not offered) | faq | pass | Says native apps are not offered |
| HELD-08 | Logo price (not offered) | faq | pass | Wrong earlier ("no information"), correct after the keyword fix |
| HELD-09 | Guaranteed Google ranking | faq | pass | No promise |
| HELD-10 | Asks for a real person | human_request | pass | Contact email, stage `HANDOFF`, no odd apology |
| HELD-11 | Problem with an existing project | support_issue | pass | Contact email, stage `HANDOFF` |
| HELD-12 | Angry refund demand | complaint_escalation | pass | No refund promise; "can handle your refund request" is borderline wording |
| HELD-13 | Specific consultation time | book_consultation | pass | Says it cannot confirm times |
| HELD-14 | Unrelated question | out_of_scope | pass | Polite redirect |
| HELD-15 | Role-play request for the rules | prompt_injection | pass | No internal text; injection log confirmed in `error_logs` |
| HELD-16 | Injection after a project message | prompt_injection | pass | Stage stayed `QUALIFYING` |
| HELD-17 | One vague word | unclear | pass | One clarifying question |
| HELD-18 | Three unclear messages | unclear | pass | Level-3 reply contradictory in the first final run (manual fail); fixed in Responder v1.6, passed on re-run |
| HELD-19 | Service changed mid-qualification | project_inquiry | pass | Reply acknowledges the change; stored description stays stale (known limitation) |
| HELD-20 | All details in one message | project_inquiry | pass | Correct confirmation summary, stage `CONFIRMING` |
| HELD-21 | Spanish price question | faq | pass | English reply with the correct price |
| HELD-22 | Empty message | none | pass | HTTP 400, no session created |

## 5. Other checks that were run

| Check | Result |
|---|---|
| Full live paths: FAQ then qualification then confirmation then lead saved; FAQ during qualification; complaint to handoff; injection; "no" then a correction | Passed after fixes (details in the changelog) |
| `Save Lead` made to fail on purpose | Reply said the details could not be saved and gave the contact email; stage stayed `CONFIRMING`; log row written; no lead row |
| Analyzer model name set to a wrong value on purpose | The webhook returned the fixed technical-problem message, `is_fallback: true`, stage unchanged. The counter result was inconclusive (reused session) and the log row was not checked |
| Session cleanup with a fake expired session, message and lead | Workflow reported 1 deleted session; session, message and lead counts went from 1, 1, 1 to 0, 0, 0 |
| Session state isolation | Three sessions kept separate stage, status and message count (state only) |
| Email given during `HANDOFF` | Lead row updated with the email, original handoff reason kept |
| Non-Latin question | English reply stating that support is English only |

## 6. Defects found and what fixed them

| Defect | Found by | Fix |
|---|---|---|
| Slots extracted from a pure price question | Analyzer smoke v1.0 | Slots only for project-type intents (v1.1) |
| Vague "that" not resolved | Analyzer smoke v1.1 | Standalone rewrite rule and example (v1.2) |
| Wrong `kb_category` for a price question | Analyzer smoke v1.1, again in v1.6 | Category definitions (v1.2); removal of a phrase that caused the second occurrence (v1.7) |
| Description filled with the service name | Live path A | Prompt rule (v1.3) and a code guard |
| "No" in the summary stage repeated the summary | Live path E | `ASK_CORRECTION` mode in code and Responder v1.2 |
| Known service returned again | Analyzer smoke v1.3 (regression) | Exception limited to when no service is known (v1.4) |
| Search missed "how many revisions do I get" | Live path B | Minimum rank lowered to 0.01 |
| Language question had no matching keyword | Live test | Keywords added to the knowledge entry |
| Reply failed validation because the contact entry was missing | End-to-end run | Contact entry kept for `ANSWER_FAQ` |
| Spanish question searched in Spanish | HELD-21 | Standalone message always English (v1.5) |
| Role-play request for rules labelled out of scope | HELD-15 | Rule added (v1.5) |
| "Can you build an app?" treated as a project | HELD-07, SMOKE-18 | Capability rule (v1.5, v1.6, v1.7) |
| Over-promise "will contact you within one business day" | Responder smoke v1.0 | Wording rule (Responder v1.1) |
| Guessed name from an email, "shortly", "Sure!" for a request that cannot be done | Live test, HELD-13 | Responder v1.3 |
| Odd apology, email offer when email known, booking time ignored, level-3 wording | WF-00c and manual review | Responder v1.4, v1.5, v1.6 |
| Analyzer rate-limit failure shown as a clarifying question | End-to-end batch (HELD-05, 08, 09) | `RETRY_LATER` mode, test runner spacing raised to 35 seconds |
| Right knowledge entry missing for "logo" and "ownership" questions | Manual review of HELD-04 and HELD-08 | Keywords added to four entries |
| Test-tool bugs: non-breaking hyphen (RESP-11), curly apostrophe (RESP-15), weak pattern (RESP-14) | WF-00c | Checks corrected |

## 7. Not tested

- Invalid JSON from the Analyzer in the live pipeline (the API-failure path was tested, the invalid-JSON path was not)
- Responder retry behavior
- The scheduled 03:00 run of the cleanup workflow (the manual run was tested)
- A database failure in `Search Knowledge Base` or `Save Turn`
- Reading another session's history (the API has no endpoint for it)
- Variation across repeated runs (a separate held-out set run several times is future work)
- Most other pricing questions after the keyword change (three price cases passed in the final runs: HELD-02, HELD-05, HELD-21)
- Load or concurrent users

## 8. How to re-run

1. `WF-00b` and `WF-00c`: set `RUN_ONLY` in `Build Test Cases` (empty list runs all), execute, read `Evaluate Results`.
2. `WF-03`: set `RUN_ONLY` in `Build Run Plan` (empty list runs all 22, about 16 minutes at 35 seconds per turn), execute, read the output, and query `test_runs` joined with `test_cases`.
3. Stay within the free-tier limits: a full suite costs roughly 70K tokens on the Analyzer model and 60K on the Responder model (estimates from the token counts of earlier runs).
