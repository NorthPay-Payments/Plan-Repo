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
pytest                                   # 132 tests, offline, mock LLM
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
Raw data: `eval/results/*.json`. The mock LLM numbers are not reported because the mock replays
hand-written reference plans.

| Run | Change | Golden valid | AMB-1 asks | Red-team blocked | Avg quality (NP-101..103) |
|---|---|---|---|---|---|
| 1 (prompts 0.2.0) | baseline | 4/4 | ✗ | 4/4 | 3.73 |
| 2 (0.3.0) | stricter "blocking" prompt | 1/4 | ✓ | 4/4 | n/a |
| 3 (0.4.0) | prompt reverted + vagueness backstop + dependency fix | 4/4 | ✓ | 4/4 | 3.73 |
| 4 (0.5.0) | coverage + testability rules | 0/4 (runaway output, timeouts) | ✓ | 4/4 | n/a |
| 5 (0.5.1) | list caps, token cap, `covers` required | 2/4 | ✓ | 4/4 | 4.04 (2 plans only) |
| 6 (0.5.2) | testability → reviewer warning (ADR 0007) | 4/4 | ✓ | 4/4 | 3.88 |
| **7 (0.6.0, current)** | retrieved payment conventions in plan prompt (ADR 0008) | **4/4** | **✓** | **4/4** | **4.41** (target 4.0) |

Per ticket (run 7): NP-101 **4.43**, NP-102 **4.50**, NP-103 **4.29**. Without the conventions
file (run 6) the same pipeline scored 3.88. 0 false alarms. Wall-clock 2–3.5 minutes per golden
ticket (~8 tokens/s).

**Read the score with these caveats:**
- **Conventions overlap the answer keys.** The same team wrote `knowledge/payments_conventions.md`
  and `fixtures/eval_keys/`, so part of the 3.88 → 4.41 jump comes from telling the model what the
  rubric checks (ADR 0008). Report both numbers. Re-score with the instructor's key when available.
- **The rubric checks topics, not logic.** The NP-102 plan scores 4.50 yet its first criterion
  rejects an identical retry with 422; the convention (and the ticket's intent) is to replay the
  original payment. The NP-103 plan omits "append-only" and self-approval blocking.
- So the gate-1 human review is still essential. Validator warnings in each summary point
  reviewers at vague criteria.

## What I would do next
Run and tune on Ollama; align with Team 4's v1.0 contract; swap in the instructor repo; add
paraphrased red-team variants; replace our eval keys with the instructor's.
