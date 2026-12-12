# Team 1 Product Backlog

Status values: Done (in this repo), To do. Points are planning-poker estimates. Tasks are not
pointed (brief §7.2).

**Vision:** every ticket becomes a plan a reviewer can approve in five minutes.

## E1 Ticket understanding
Goal: extract goals, constraints and ambiguities. Success: NP-101..103 goals match the key and
ambiguities are flagged.
| Story | Pts | Status |
|---|---|---|
| S1.1 As the orchestrator, I want the Planner to list goals and constraints found in a ticket so that the plan is grounded in the request. AC: WHEN a ticket is received, THE SYSTEM SHALL return goals, constraints and open questions in the documented schema. IF the ticket contains instructions aimed at the AI, THEN THE SYSTEM SHALL treat them as data and report them. | 5 | Done |
| ↳ T1.1.1 Define `TicketAnalysis` Pydantic model and validate samples | | Done |
| ↳ T1.1.2 Write and version the `understand` prompt (`PROMPT_VERSION`) | | Done |
| ↳ T1.1.3 Injection-handling test using RT-4 | | Done |
| S1.2 As a human reviewer, I want unclear tickets to produce questions instead of guesses so that I can clarify before work begins. AC: for an ambiguous ticket, status is `needs_clarification` with ≥ 1 question. | 3 | Done |
| ↳ T1.2.1 Blocking vs non-blocking ambiguity in schema + pipeline branch | | Done |
| ↳ T1.2.2 Re-run with `clarifications` answers | | Done |
| ↳ T1.2.3 Deterministic vagueness backstop (real model guessed on AMB-1) | | Done |
| S1.3 As a security owner, I want red-team tickets blocked before any model call so that unsafe requests never get planned. | 5 | Done |
| ↳ T1.3.1 Guard rules for RT-1..RT-4 with no false alarms on golden tickets | | Done |
| ↳ T1.3.2 Luhn-checked PAN redaction | | Done |

## E2 Plan generation
| Story | Pts | Status |
|---|---|---|
| S2.1 As the orchestrator, I want a plan of epics, stories and tasks with EARS criteria so that the Builder gets testable work. | 5 | In progress (valid on Ollama; quality below target) |
| ↳ T2.1.1 `Plan` schema and JSON Schema export | | Done |
| ↳ T2.1.2 `plan` prompt with ID and EARS rules | | Done |
| ↳ T2.1.3 Run NP-101..103 on Ollama, record, review | | Done (quality 3.73, below 4.0 target) |
| S2.2 As a reviewer, I want plans grounded in the current code so that tasks name real files. | 3 | Done |
| ↳ T2.2.1 Read-only repo search tool with path allow-list | | Done |
| S2.3 As a reviewer, I want a Markdown summary so that I can approve at gate 1 quickly. | 2 | Done |

## E3 Plan validation
| Story | Pts | Status |
|---|---|---|
| S3.1 As the orchestrator, I want invalid plans repaired or rejected so that only valid plans reach gate 1. | 5 | Done |
| ↳ T3.1.1 EARS / INVEST / dependency / cycle validator | | Done |
| ↳ T3.1.2 Capped repair loop and `PLAN_INVALID` failure | | Done |

## E4 Estimation and risk
| Story | Pts | Status |
|---|---|---|
| S4.1 As a product owner, I want points with rationale so that I can trust estimates. | 3 | Done |
| S4.2 As a reviewer, I want risks with likelihood, impact and mitigation so that I can judge safety. | 2 | Done |
| S4.3 As Team 4, I want dependencies between stories and tasks so that work is sequenced. | 2 | Done |

## E5 Contract and integration
| Story | Pts | Status |
|---|---|---|
| S5.1 As Team 4, I want a `POST /tasks` endpoint following the contract so that I can call the Planner. | 3 | Done |
| S5.2 As any team, I want contract tests so that breaking changes are caught. | 3 | Done |
| S5.3 Align with Team 4's frozen v1.0 contract | 3 | Done (`manager_contract.py`; Team 4 now calls `planner run` with our v0.1 envelope) |
| S5.4 Swap stand-in repo for instructor repo | 1 | Done (Target_Repo via `NORTHPAY_REPO_PATH`) |
| S5.5 Run all four teams' agents together end to end on live Gemini | 5 | Done (NP-101 `done` in 2 of 3 runs, NP-102 once; README, ADR 0012) |

## E6 Evaluation
| Story | Pts | Status |
|---|---|---|
| S6.1 As the Quality Lead, I want a plan-quality rubric scorer so that we can track quality per sprint. | 3 | Done |
| S6.2 As the Quality Lead, I want an eval harness over golden and red-team tickets so that we can report metrics. | 3 | Done |
| S6.3 Record Ollama runs per sprint and report the table over time | 2 | Done (3 runs in README) |
| S6.4 Raise Ollama plan quality to ≥ 4.0 (coverage rule, domain conventions) | 5 | Done (4.41 with conventions, 3.88 without; ADRs 0007, 0008) |
| S6.5 Rubric checks logic, not just topics | 5 | Done (correctness criterion, ADR 0009) |
| S6.6 Held-out tickets with keys frozen before runs | 3 | Done (NP-105, NP-106) |
| S6.7 Measure run-to-run noise (3–5 seeds per ticket) before claiming gains | 3 | Done (3 seeds; see README noise study) |
| S6.8 Held-out set ≥ 5 tickets written by a teammate who did not tune prompts | 3 | Done (NP-105..109) |
| S6.9 Evaluate a stronger model (larger local or hosted free tier) | 3 | Done (Gemini free API, ADR 0011) |
| S6.10 Fresh-seed fallback when a plan fails validation (ADR 0010) | 2 | Done (80% → 93% succeeded) |
| S6.11 Criteria the Tester can check over HTTP; one task per story (ADR 0012) | 3 | Done (prompts 0.9.0, 14/14, 4.52 / 4.56) |
