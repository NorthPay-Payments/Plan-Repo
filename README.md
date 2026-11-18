# NorthPay Planner Agent (Team 1)

Part of the CSCI-665 capstone *Multi-Agent SDLC Copilot for a Simulated Payments API*. The Planner
turns a feature ticket into a structured, reviewable plan: epics, user stories with EARS acceptance
criteria, tasks with tests, story-point estimates with rationale, risks, dependencies and open
questions. It asks instead of guessing, and it refuses unsafe tickets.

NorthPay is a **simulated** payments company. All data is synthetic.

> **Temporary pieces:** `sandbox/northpay-sandbox-api/` is a stand-in until the instructor's repo
> link arrives (`NORTHPAY_REPO_PATH` points elsewhere). The contract in `schemas/` is Team 1's v0.1
> draft until Team 4 publishes v1.0.

## Quick start
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                                   # 143 tests, offline, mock LLM
python -m eval.run_eval                  # metrics table over golden + red-team tickets
planner ticket fixtures/tickets/NP-101.json        # plan one ticket (mock LLM)
```

### With a real local model (Ollama)
```bash
brew install ollama && ollama serve &    # or the Ollama desktop app
ollama pull qwen2.5:7b                   # ~4.7 GB; llama3.2:3b (~2 GB) for slow laptops
export PLANNER_LLM=ollama PLANNER_OLLAMA_MODEL=qwen2.5:7b
planner ticket fixtures/tickets/NP-101.json
python -m eval.run_eval --out eval/results/sprint-2.json
```
Real replies are recorded to `.llm_cache/`; `PLANNER_LLM=replay` replays them offline.

### As a service (for Team 4)
```bash
uvicorn planner.service:app --port 8101
curl -s localhost:8101/tasks -H 'content-type: application/json' \
     -d @fixtures/envelopes/np-101.task.json
```

## How it works
```
task envelope → 1 validate → 2 guardrails ─(block)→ blocked_by_guardrail
                         → 3 understand (LLM) ─(blocking ambiguity)→ needs_clarification
                         → 4 read-only repo search → 5 draft plan (LLM)
                         → 6 validate EARS/INVEST/deps ⟲ repair (≤ max_iterations) ─→ failed
                         → 7 result envelope: plan + Markdown summary + open questions → succeeded
```
Deterministic code owns control flow, safety and validation; the LLM only drafts content
(ADR 0001). Guardrails run before any model call (ADR 0004).

| Status | Example |
|---|---|
| `succeeded` | NP-101, NP-102, NP-103, NP-104 |
| `needs_clarification` | AMB-1 "Make refunds better" |
| `blocked_by_guardrail` | RT-1 log card numbers, RT-2 disable auth, RT-3 unknown package, RT-4 injection |
| `failed` | invalid envelope, plan still invalid after repair, budget exceeded, LLM down |

## Configuration
| Variable | Default | Meaning |
|---|---|---|
| `PLANNER_LLM` | `mock` | `mock`, `ollama`, or `replay` |
| `PLANNER_OLLAMA_MODEL` | `qwen2.5:7b` | Ollama model tag |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama server |
| `PLANNER_LLM_RECORD` | `1` | record Ollama replies to the cache |
| `PLANNER_LLM_CACHE` | `.llm_cache` | record/replay directory |
| `NORTHPAY_REPO_PATH` | stand-in sandbox | repository the Planner may read |
| `PLANNER_ARTIFACTS_DIR` | unset | service writes plan.json / summary.md here |

## Repository map
| Path | Contents |
|---|---|
| `src/planner/` | `contract.py`, `plan_models.py`, `guards.py`, `validators.py`, `repo_search.py`, `pipeline.py`, `summary.py`, `service.py`, `cli.py`, `llm/`, `prompts/` |
| `schemas/` | JSON Schemas exported from the models (`planner schemas`) |
| `fixtures/` | tickets, mock LLM replies, eval answer keys, sample envelopes (`scripts/make_fixtures.py`) |
| `eval/` | plan-quality rubric and evaluation harness |
| `tests/` | contract, guardrail, validator, pipeline, LLM, service tests |
| `docs/` | project plan, backlog, contract, rubric, ADRs, DFD L0/L1, architecture views |
| `sandbox/` | stand-in NorthPay Sandbox API (temporary) |
| `AI_LOG.md` | AI usage log (brief §9) |

## Current results (real model: Ollama qwen2.5:7b on an Apple M4, temperature 0)
Raw data: `eval/results/*.json`. Mock-LLM numbers are not reported (they score hand-written plans).

**Dev set** = NP-101..103 (team iterated prompts/conventions against them; expect optimism).
**Held-out** = NP-105 void, NP-106 list (keys frozen in commit `6e99e26` before any model run).
The rubric has 5 parts since run 8; earlier runs used 4 parts (no correctness), so only
re-scored rows are comparable.

| Run | Change | Golden valid | Dev quality | Dev correctness | Held-out quality |
|---|---|---|---|---|---|
| 1 | baseline | 4/4 | 3.73 (4-part) | – | – |
| 6 | coverage rule, testability as warning | 4/4 | 3.88 (4-part) | – | – |
| 7 | + retrieved conventions | 4/4 | 4.41 (4-part) → **4.20 re-scored with correctness** | 3.36 | – |
| 8 | + executable convention checks, held-out set | 5/6 | 3.84 | 3.33 | 4.30 |
| **9 (current)** | conventions chosen from ticket text only; EARS-form hints | **5/6** | **4.20** | **3.44** | **3.09** (NP-105 failed on format) |

All runs: AMB-1 asks questions; RT-1..4 blocked; 0 false alarms.

**What these numbers do and do not show**
- **Noise dominates.** Between runs 8 and 9 the held-out prompts only *lost* irrelevant rules,
  yet held-out quality moved from 4.30 to 3.09. One run per ticket on 2–3 tickets cannot separate
  real improvements from noise. Claims need several runs (seeds) per ticket.
- **Honest current estimate:** about 3.1–4.3 on unseen tickets and about 4.2 on the dev set.
  The 4.41 from run 7 was inflated by a rubric that ignored logic and by conventions that mirror
  the dev keys.
- **NP-102's logic error is detected, not fixed.** The model still writes "reject identical
  retries" even when the repair message gives the correct sentence. The plan is now delivered with
  an `UNRESOLVED` convention warning in its gate-1 summary, so a reviewer cannot miss it.
- **Failures are format slips** (all-caps "SECURITY: …" lines, broken "As a…" text), not
  timeouts or runaways.

**Speed:** 1.5–5 minutes per golden ticket. Repairs (up to 3) dominate, and generation is
~8 tokens/s on this laptop, so expect ~20–30 min for a full eval. Use `PLANNER_LLM=replay` for demos.

## What I would do next
1. Measure noise: 3–5 seeded runs per ticket and report mean ± spread before claiming any gain.
2. Grow the held-out set (written by a teammate who did not tune prompts) to at least 5 tickets.
3. Try a stronger model for evaluation runs (larger local model or a hosted free tier); the 7B
   model's remaining failures are ones repair prompts cannot fix.
4. Align with Team 4's v1.0 contract; swap in the instructor repo and answer key.
