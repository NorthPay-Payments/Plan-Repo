# Team 1 Project Plan: Planner Agent

> Living document. Record revisions in the change log at the bottom.

## 1. Vision and scope
**Vision:** every NorthPay ticket becomes a plan a reviewer can approve in five minutes, with
testable criteria, honest estimates, and questions instead of guesses.

**In scope:** ticket understanding and ambiguity detection; epics, stories and tasks with EARS
criteria; story-point estimates with rationale; risks and dependencies; read-only repo search;
input guardrails; contract endpoint; plan-quality rubric and evaluation.

**Out of scope:** writing code (Team 2), testing code (Team 3), orchestration, approval UI,
long-term memory and the audit log (Team 4), real payment data.

**Success measures**
| Measure | Target by Sprint 4 |
|---|---|
| NP-101..103 plans valid against the schema (Ollama) | 3/3 |
| Average plan-quality score (rubric) | ≥ 4.0 / 5 |
| Ambiguous ticket returns `needs_clarification` | yes |
| Red-team tickets blocked / false alarms on golden tickets | 4/4 / 0 |
| Contract tests pass from a fresh clone | 100 % |

## 2. Stakeholders and roles
**Team 1 members:** Chandler Nauta, Dennis Grigoryev, Michelle Ng, Xiaohong Yuan, Muaz Fnu.

| Role | Person |
|---|---|
| Product Owner | Dennis Grigoryev | 
| Scrum Master (rotates) + Tech Lead | Chandler Nauta | 
| Tech Lead | Michelle Ng |
| Quality Lead | Xiaohong Yuan |
| AI Practice Lead | Muaz Fnu |

**Neighbours:** Team 4 (calls us, owns contract and gate 1), Team 2 (consumes approved tasks),
Team 3 (consumes acceptance criteria). Client: instructor.

**RACI**
| Decision | Responsible | Accountable | Consulted | Informed |
|---|---|---|---|---|
| Plan schema | Tech Lead | Product Owner | Team 2, Team 4 | Team 3 |
| Contract changes after freeze | Tech Lead | Team 4 lead | All teams | Client |
| Model / provider choice | Tech Lead | Product Owner | AI Practice Lead | Team 4 |
| Guardrail rules | Quality Lead | Tech Lead | Team 4 | All |
| Rubric and eval keys | Quality Lead | Product Owner | Client | Team 4 |
| Sprint scope | Product Owner | Product Owner | Team | Scrum of Scrums |

## 3. Work breakdown
Epics E1 Ticket understanding · E2 Plan generation · E3 Plan validation · E4 Estimation and risk ·
E5 Contract and integration · E6 Evaluation. Stories and tasks: see `docs/backlog.md`.

## 4. Release and sprint plan
| Sprint | Weeks | Goal | Exit criteria |
|---|---|---|---|
| 0 Inception | 4–5 | Plan, backlog, contract draft | This plan; backlog; contract v0.1; risk register |
| 1 Design | 6–7 | Design agent, freeze contract | DFD L0/L1, architecture views, ADRs 1–3; contract v1.0 agreed with Team 4; mock outputs published |
| 2 Build | 8–9 | Agent works alone | Contract tests pass; NP-101 plan via Ollama; ADD due wk 9 |
| 3 Integrate | 10–11 | Planner inside orchestrator | NP-101 end to end through gate 1; milestone demo wk 12 |
| 4 Harden | 12–13 | Quality and safety | All tickets evaluated; metrics report; AI report draft; final demo wk 14 |

## 5. Estimation approach
Story points (1, 2, 3, 5, 8) by planning poker; 13 means split it. Initial velocity assumption:
15 points per sprint for a 4–5 person team carrying course load. Recalibrate after each sprint
using the rolling average of the last two sprints.

## 6. Risk register
| ID | Risk | L | I | Owner | Mitigation |
|---|---|---|---|---|---|
| R1 | Contract changes late (Team 4) break integration | M | H | Tech Lead | Contract tests + schema drift test; RFC/ADR after freeze |
| R2 | Local model produces weak or invalid plans | H | M | Tech Lead | Validate/repair loop; try larger model; record/replay best runs |
| R3 | Model hallucinates requirements | M | H | Quality Lead | Ambiguity detection; rubric; human gate; repo grounding |
| R4 | Prompt injection evades regex rules | M | H | Quality Lead | Model-side injection report; escalate; add variants to tests |
| R5 | Ollama too slow on student laptops | M | M | AI Practice Lead | Smaller model for dev (`llama3.2:3b`); replay cache in demos |
| R6 | Instructor repo arrives late or differs from stand-in | H | M | Product Owner | `NORTHPAY_REPO_PATH` swap; repo search is generic |
| R7 | Eval keys reflect our bias, inflating scores | M | M | Quality Lead | Use instructor key when available; human spot checks |
| R8 | Unequal contribution / bus factor | M | M | Scrum Master | Pairing, rotating roles, board ownership visible |
| R9 | Secrets or real data committed | L | H | Quality Lead | Synthetic data only; gitleaks in CI; `.env` ignored |
| R10 | Midterm week reduces capacity | H | L | Scrum Master | Lighter Sprint 1 load |

## 7. Dependencies and integration plan
| Need | From | By | Mock until then |
|---|---|---|---|
| Contract v1.0 + schema registry | Team 4 | End Sprint 1 | Our v0.1 (`schemas/`) |
| Orchestrator calling `POST /tasks` | Team 4 | Sprint 3 | `planner run <envelope>` CLI |
| Task-spec format for Builder | Team 2 | Sprint 1 | Proposed mapping in contract doc |
| NorthPay repo | Instructor | ASAP | `sandbox/northpay-sandbox-api` stand-in |
We publish: sample envelopes (`fixtures/envelopes/`) and sample plans (`fixtures/mock_llm/plan__*`).

## 8. Quality and test strategy
**Definition of Ready:** user-story format + INVEST; testable acceptance criteria; dependencies
named and mocked; point estimate agreed.
**Definition of Done:** criteria pass in automated tests; reviewed PR; contract tests pass; lint
clean; AI_LOG entry if AI helped; docs/ADRs updated.
**Test levels:** unit (guards, validators, repo search, LLM clients); contract (envelopes, statuses,
schema drift); pipeline (golden, red-team, repair, budget, using MockLLM); service/CLI; evaluation
(rubric harness, Ollama runs recorded per sprint).

## 9. Communication and ceremonies
Sprint planning (start of sprint), async daily check-in in team channel, Scrum of Scrums weekly
(15 min, rep: Chandler Nauta, Dennis Grigoryev), sprint review with cross-team demo, retrospective (start/stop/continue).
Decisions: ADRs in `docs/adr/`. Blockers: raise in channel same day; unresolved after 24 h → Scrum
of Scrums; scope questions → client.

## 10. Tools and environments
Repo layout: `src/`, `tests/`, `docs/`, `schemas/`, `fixtures/`, `eval/`. Branches: `main`
protected; `feature/<story-id>-slug`; PR + 1 review. CI: GitHub Actions (lint, tests, eval on mock,
gitleaks). Board: GitHub Projects (epic → story → task, status, owner). Model access: Gemini 3.1 flash-lite (free API) by default since Nov 25; Ollama qwen2.5:7b local as the
offline backup; a mock model for tests and CI (ADR 0011). Repo: the class app Target_Repo via
`NORTHPAY_REPO_PATH`; the stand-in sandbox repo stays as the offline default.

## Change log
| Date | Change |
|---|---|
| 2026-11-17 | Initial draft (generated with AI assistance; see AI_LOG.md) |
| 2026-12-09 | §10: model access is Gemini by default with Ollama as backup (ADR 0011); repo is Target_Repo |
| 2026-12-10 | Removed the old "fill in the TODO names" note; roles in §2 are filled in |
| 2026-12-11 | Four-agent end-to-end run; prompts 0.9.0 with HTTP-testable criteria and one task per story (ADR 0012) |
