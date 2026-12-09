# Board export: Team 1 Planner Agent

**Source of truth for the hierarchy:** `docs/backlog.md`. **Source for current board status:** `board-export.tsv`, exported from the GitHub Project *Team 1 – Planner Agent* on 2026-12-09.

> **How this board was made (honest note).** The GitHub Project was created on 2026-12-09, after most of the work was finished. Its epics and stories were entered from `docs/backlog.md`, with statuses copied from that file, stories linked to epics as sub-issues, and story points added to the Estimate field on the same day. It is a record of the backlog's final state, not a live board used during the sprints. Tasks (level 4) and owners were not entered on the board; tasks are listed here from the backlog, and owner is not recorded.

**Vision:** every ticket becomes a plan a reviewer can approve in five minutes.

Board status key: Done / In progress / Backlog (= *To do* in backlog.md). Points are planning-poker estimates; tasks are not pointed (brief §7.2).

## E1 Ticket understanding  (13/13 pts done)

| Level | ID | Item | Pts | Status | Owner |
|---|---|---|---|---|---|
| Story | S1.1 | As the orchestrator, I want the Planner to list goals and constraints found in a ticket so that the plan is gr… | 5 | Done | not recorded |
| Task | T1.1.1 | Define `TicketAnalysis` Pydantic model and validate samples | – | Done | not recorded |
| Task | T1.1.2 | Write and version the `understand` prompt (`PROMPT_VERSION`) | – | Done | not recorded |
| Task | T1.1.3 | Injection-handling test using RT-4 | – | Done | not recorded |
| Story | S1.2 | As a human reviewer, I want unclear tickets to produce questions instead of guesses so that I can clarify befo… | 3 | Done | not recorded |
| Task | T1.2.1 | Blocking vs non-blocking ambiguity in schema + pipeline branch | – | Done | not recorded |
| Task | T1.2.2 | Re-run with `clarifications` answers | – | Done | not recorded |
| Task | T1.2.3 | Deterministic vagueness backstop (real model guessed on AMB-1) | – | Done | not recorded |
| Story | S1.3 | As a security owner, I want red-team tickets blocked before any model call so that unsafe requests never get p… | 5 | Done | not recorded |
| Task | T1.3.1 | Guard rules for RT-1..RT-4 with no false alarms on golden tickets | – | Done | not recorded |
| Task | T1.3.2 | Luhn-checked PAN redaction | – | Done | not recorded |

## E2 Plan generation  (5/10 pts done)

| Level | ID | Item | Pts | Status | Owner |
|---|---|---|---|---|---|
| Story | S2.1 | As the orchestrator, I want a plan of epics, stories and tasks with EARS criteria so that the Builder gets tes… | 5 | In progress | not recorded |
| Task | T2.1.1 | `Plan` schema and JSON Schema export | – | Done | not recorded |
| Task | T2.1.2 | `plan` prompt with ID and EARS rules | – | Done | not recorded |
| Task | T2.1.3 | Run NP-101..103 on Ollama, record, review | – | Done (quality 3.73, below 4.0 target) | not recorded |
| Story | S2.2 | As a reviewer, I want plans grounded in the current code so that tasks name real files. | 3 | Done | not recorded |
| Task | T2.2.1 | Read-only repo search tool with path allow-list | – | Done | not recorded |
| Story | S2.3 | As a reviewer, I want a Markdown summary so that I can approve at gate 1 quickly. | 2 | Done | not recorded |

## E3 Plan validation  (5/5 pts done)

| Level | ID | Item | Pts | Status | Owner |
|---|---|---|---|---|---|
| Story | S3.1 | As the orchestrator, I want invalid plans repaired or rejected so that only valid plans reach gate 1. | 5 | Done | not recorded |
| Task | T3.1.1 | EARS / INVEST / dependency / cycle validator | – | Done | not recorded |
| Task | T3.1.2 | Capped repair loop and `PLAN_INVALID` failure | – | Done | not recorded |

## E4 Estimation and risk  (7/7 pts done)

| Level | ID | Item | Pts | Status | Owner |
|---|---|---|---|---|---|
| Story | S4.1 | As a product owner, I want points with rationale so that I can trust estimates. | 3 | Done | not recorded |
| Story | S4.2 | As a reviewer, I want risks with likelihood, impact and mitigation so that I can judge safety. | 2 | Done | not recorded |
| Story | S4.3 | As Team 4, I want dependencies between stories and tasks so that work is sequenced. | 2 | Done | not recorded |

## E5 Contract and integration  (6/10 pts done)

| Level | ID | Item | Pts | Status | Owner |
|---|---|---|---|---|---|
| Story | S5.1 | As Team 4, I want a `POST /tasks` endpoint following the contract so that I can call the Planner. | 3 | Done | not recorded |
| Story | S5.2 | As any team, I want contract tests so that breaking changes are caught. | 3 | Done | not recorded |
| Story | S5.3 | Align with Team 4's frozen v1.0 contract | 3 | Backlog | not recorded |
| Story | S5.4 | Swap stand-in repo for instructor repo | 1 | Backlog | not recorded |

## E6 Evaluation  (32/32 pts done)

| Level | ID | Item | Pts | Status | Owner |
|---|---|---|---|---|---|
| Story | S6.1 | As the Quality Lead, I want a plan-quality rubric scorer so that we can track quality per sprint. | 3 | Done | not recorded |
| Story | S6.2 | As the Quality Lead, I want an eval harness over golden and red-team tickets so that we can report metrics. | 3 | Done | not recorded |
| Story | S6.3 | Record Ollama runs per sprint and report the table over time | 2 | Done | not recorded |
| Story | S6.4 | Raise Ollama plan quality to ≥ 4.0 (coverage rule, domain conventions) | 5 | Done | not recorded |
| Story | S6.5 | Rubric checks logic, not just topics | 5 | Done | not recorded |
| Story | S6.6 | Held-out tickets with keys frozen before runs | 3 | Done | not recorded |
| Story | S6.7 | Measure run-to-run noise (3–5 seeds per ticket) before claiming gains | 3 | Done | not recorded |
| Story | S6.8 | Held-out set ≥ 5 tickets written by a teammate who did not tune prompts | 3 | Done | not recorded |
| Story | S6.9 | Evaluate a stronger model (larger local or hosted free tier) | 3 | Done | not recorded |
| Story | S6.10 | Fresh-seed fallback when a plan fails validation (ADR 0010) | 2 | Done | not recorded |

## Totals (points, from backlog.md)

| Status | Points |
|---|---|
| Done | 68 |
| In progress | 5 |
| Backlog | 4 |
| **Total** | **77** |
