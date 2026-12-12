# NorthPay Planner Agent (Team 1)

Part of the CSCI-665 capstone *Multi-Agent SDLC Copilot for a Simulated Payments API*. The Planner
turns a feature ticket into a structured, reviewable plan: epics, user stories with EARS acceptance
criteria, tasks with tests, story-point estimates with rationale, risks, dependencies and open
questions. It asks instead of guessing, and it refuses unsafe tickets.

NorthPay is a **simulated** payments company. All data is synthetic.

**Demo video (about 3 minutes):** [watch on Google Drive](https://drive.google.com/file/d/1cnGe3qTLoiM9uAH7r9pPqvuJhIIpKS0E/view). The script it follows is
[`docs/demo-script.md`](docs/demo-script.md).

> **Repos:** this repo is [NorthPay-Payments/Plan-Repo](https://github.com/NorthPay-Payments/Plan-Repo).
> The class app is `NorthPay-Payments/Target_Repo` (private); clone it and set `NORTHPAY_REPO_PATH`
> to plan against it. `sandbox/northpay-sandbox-api/` is the older stand-in and still the default,
> because the eval results and mock plans were made on it. The manager (Team 4,
> [Govern-Repo](https://github.com/NorthPay-Payments/Govern-Repo)) calls `planner run` with our native
> v0.1 envelope through its own adapter (`adapters/planner.py`) and builds `outputs.builder_tasks`
> in order. Give the Planner at least **30,000 tokens and 300 s**; a real Gemini run uses about
> 4,300–10,800 tokens (prompts 0.9.0), and waiting out Gemini's overload retries has taken up to 322 s. The older manager "1.0" format below is still accepted but Team 4 does not use it.

## Quick start
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                                   # 244 tests, offline, mock LLM
python -m eval.run_eval                  # metrics table over golden + red-team tickets
planner ticket fixtures/tickets/NP-101.json        # plan one ticket (mock LLM)
```

### With the Gemini API (free tier; team default for real runs)
1. Create a key at Google AI Studio (aistudio.google.com, "Get API key").
2. Put it in `.env` in the project root (already git-ignored; never commit it):
   ```
   GEMINI_API_KEY=your-key-here
   ```
3. Run:
```bash
planner --llm gemini ticket fixtures/tickets/NP-101.json
python -m eval.run_eval --llm gemini --out eval/results/gemini.json
```
Model: `PLANNER_GEMINI_MODEL` (default `gemini-3.1-flash-lite`; the 2.5 models are closed to new
keys, and larger flash models such as `gemini-3.8-flash` were often overloaded (HTTP 503) when tested). Rate-limit replies (HTTP 429) are
retried after the wait the API suggests. Free-tier prompts may be used by Google to improve its
products, so send only fictional data (all fixtures here are fictional). Tests and CI never call
the API.

### With a real local model (Ollama, offline backup)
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
The same endpoint (and `planner run`) also takes the manager's "1.0" task,
`{"contract_version": "1.0", "run_id", "agent": "planner", "attempt", "inputs": {"ticket_id"}}`,
and answers in its result shape (`status`, `outputs`, `errors` as strings; metrics and artifacts
go inside `outputs`). Ticket text comes from `inputs.ticket`, `inputs.title`/`description`, or
`<ticket_id>.json` in `PLANNER_TICKETS_DIR`. Example: `fixtures/envelopes/np-101.manager.json`;
schemas: `schemas/manager_task.v1.0.schema.json`, `schemas/manager_result.v1.0.schema.json`.
On success `outputs.builder_tasks` holds each task as a ready Builder `task_spec`, in build order.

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

## Diagrams
Context (DFD Level 0): what flows in and out of the Planner.

```mermaid
flowchart LR
    ORCH["Orchestrator (Team 4)"]
    REPO["NorthPay repository (Target_Repo, or the sandbox)"]
    LLM["LLM runtime (Gemini API; Ollama as offline backup)"]
    P0(["0.0 Plan ticket<br/>(Planner Agent)"])

    ORCH -- "task envelope (ticket, repo_ref, constraints, budget)" --> P0
    P0 -- "result envelope (plan, builder_tasks, summary, open questions, status, metrics)" --> ORCH
    REPO -- "source file excerpts (read-only)" --> P0
    P0 -- "prompts (fenced ticket data, analysis, repo excerpts)" --> LLM
    LLM -- "JSON drafts (analysis, plan)" --> P0
```

| Diagram | Shows |
|---|---|
| [DFD Level 0](docs/diagrams/dfd-level0.md) | The Planner, its three external entities and every labelled flow |
| [DFD Level 1](docs/diagrams/dfd-level1.md) | The eight internal processes and their data stores; balances with Level 0 |
| [Capability and technology views](docs/diagrams/architecture.md) | What each capability does and the tool and code that deliver it |
| [ADRs](docs/adr/) | The 11 decisions behind the design |

The sequence diagram and state machine for a whole ticket run are Team 4's
([Govern-Repo](https://github.com/NorthPay-Payments/Govern-Repo)).

## Configuration
| Variable | Default | Meaning |
|---|---|---|
| `PLANNER_LLM` | `mock` | `mock`, `ollama`, `gemini`, or `replay` |
| `GEMINI_API_KEY` | unset | Gemini key (read from the environment or `.env`) |
| `PLANNER_GEMINI_MODEL` | `gemini-3.1-flash-lite` | Gemini model name |
| `PLANNER_REPLAY_MODEL` | Ollama model | which recorded model `replay` uses |
| `PLANNER_OLLAMA_MODEL` | `qwen2.5:7b` | Ollama model tag |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama server |
| `PLANNER_OLLAMA_TEMPERATURE` | `0` | sampling temperature (0 = greedy, reproducible) |
| `PLANNER_OLLAMA_SEED` | `7` | sampling seed (only matters when temperature > 0) |
| `PLANNER_FALLBACK` | `1` | re-plan once with a fresh seed if the plan is still invalid |
| `PLANNER_LLM_RECORD` | `1` | record Ollama replies to the cache |
| `PLANNER_LLM_CACHE` | `.llm_cache` | record/replay directory |
| `NORTHPAY_REPO_PATH` | stand-in sandbox | repository the Planner may read |
| `PLANNER_FIXTURES_DIR` | `fixtures/` in a checkout, else the copy in the installed package | folder with `mock_llm/` and `tickets/` |
| `PLANNER_TICKETS_DIR` | `<fixtures>/tickets` | ticket files for the manager format (wins over `PLANNER_FIXTURES_DIR`) |
| `PLANNER_TICKETS_DIR` | `fixtures/tickets` | ticket JSON files for manager tasks that send only a `ticket_id` |
| `PLANNER_ARTIFACTS_DIR` | unset | service writes plan.json / summary.md here |

## Repository map
| Path | Contents |
|---|---|
| `src/planner/` | `contract.py`, `manager_contract.py` (Govern "1.0" adapter), `handoff.py` (Builder task_specs), `plan_models.py`, `guards.py`, `validators.py`, `repo_search.py`, `pipeline.py`, `summary.py`, `service.py`, `cli.py`, `llm/`, `prompts/` |
| `schemas/` | JSON Schemas exported from the models (`planner schemas`) |
| `fixtures/` | tickets, mock LLM replies, eval answer keys, sample envelopes (`scripts/make_fixtures.py`) |
| `eval/` | plan-quality rubric and evaluation harness |
| `tests/` | contract, guardrail, validator, pipeline, LLM, service tests |
| `docs/` | project plan, backlog, contract, rubric, ADRs, DFD L0/L1, architecture views |
| `sandbox/` | stand-in NorthPay Sandbox API (temporary) |
| `AI_LOG.md` | AI usage log (brief §9) |

## Current results
Raw data: `eval/results/*.json`. Mock-LLM numbers are not reported (they score hand-written plans).

### The real class app (Target_Repo), prompts 0.9.0
`eval/results/gemini-target-repo-prompts-0.9.0.json`: Gemini at temperature 0 on all 14 tickets
with the Planner reading `NorthPay-Payments/Target_Repo` (one `app.py`, in-memory store,
`unittest`).

| | prompts 0.7.2 (`…-0.7.2.json`) | prompts 0.8.0 (`…-0.8.0.json`) | **prompts 0.9.0** |
|---|---|---|---|
| Tickets behaving as expected | 14/14 | 14/14 | **14/14** |
| Plan quality, dev / held-out | 4.71 / 4.68 | 4.58 / 4.51 | 4.52 / 4.56 (within run-to-run noise) |
| Plans naming files the app does not have | **4 of 9** (`app/api.py`, `app/webhooks.py`, `app/auth.py`) | **0 of 9** | **0 of 9** |
| Plans adding database migrations (`alembic/versions/`) | **3 of 9** | **0 of 9** | **0 of 9** |
| Criteria the Tester cannot check over HTTP, left after repair | not checked | not checked | **0** |
| Tokens per ticket | 3,500–6,800 | 3,700–6,800 | 4,300–10,800 |

The NP-102 answer key lost one logic check in 0.9.0 ("concurrent / in-flight retries handled"):
no single-request test can check it, so it is now a risk, not a criterion (see below).

**What changed:** the rubric never checked file paths, so 0.7.2 scored well while sending the
Builder to files that do not exist. The Planner only showed the model lines matching the
ticket's search words, so it usually never saw `app.py`'s structure (NP-103 and NP-104 saw no
code at all) and guessed a layout. 0.8.0 adds a code outline (every def, class and
module-level name, so the in-memory `payments = {}` is visible), a prompt rule to use files that
exist and to plan around the app as it is, and a path check that sends invented paths back for
repair. If the last repair can't fix them, the plan is kept and each path is flagged
`UNRESOLVED` for the plan reviewer, the same rule as team conventions. Persistence now shows up
where it belongs, as a risk ("plan for database migration in a future ticket"), not a task.

### All four teams' agents together (Dec 11)
We ran NP-101, NP-102 and NP-103 through Team 4's manager with every agent real and on live
Gemini: our Planner, Team 2's Builder and Team 3's Tester (inside a Linux container, because the
Tester runs generated tests only under a network-isolated `unshare` sandbox). Plan and merge gates
were auto-approved: no human was in the loop.

With prompts 0.8.0 no ticket finished without a reviewer's notes: the Tester stopped on
criteria it cannot check by sending one HTTP request at a time (a per-payment lock, a 24-hour
key expiry, a SHA-256 comparison, "IF the audit write fails, THEN return 500", an audit log no
endpoint returns). **0.9.0** fixes this at the source:
- `check_http_testable` (validator) flags such criteria and sends them back for repair, like
  invented paths; the rules stay in the plan as risks, assumptions or task details.
- `merge_tasks_per_story`: one build step per story, because Team 4 hands each task its story's
  whole acceptance list (a first task was tested on things only the second built; second tasks
  often had empty diffs).
- Conventions ([ADR 0012](docs/adr/0012-http-testable-criteria-one-task-per-story.md)): audit entries are read via `GET /audit-log`; never change the status code an
  existing endpoint returns (one plan broke an existing `400` test); each task writes its own
  new test file.

Result, no reviewer notes: **NP-101 reached `done`** (2 tasks built, tested by generated tests in
the sandbox, committed, PR description written) in 2 of 3 runs, and **NP-102 reached `done`**
once. Most remaining stops were outside the plan: the Tester's 80 % changed-line coverage bar,
the Builder's 30k token budget, retry limit or invalid model JSON, and the Builder's
auth-change guardrail on NP-103 (which should stop for a human). Live Gemini varies a lot from
run to run, so treat these as "works, not yet reliable".

### Gemini vs Ollama (S6.9; see [ADR 0011](docs/adr/0011-gemini-as-default-real-model.md))
Same 5 tickets × 3 seeds at temperature 0.7, prompts 0.7.2 for Gemini (0.6.0 for Ollama), with
the fresh-seed fallback on. A failed run counts as 0.

| | Ollama qwen2.5:7b (local) | Gemini gemini-3.1-flash-lite (free API) |
|---|---|---|
| Plans succeeded | 14/15 | **15/15** (fallback never needed) |
| Dev average per run | 4.13 ± 0.12 | **4.28 ± 0.24** |
| **Held-out average per run** | 3.46 ± 0.97 | **4.41 ± 0.14** |
| Attempts per plan | usually 2–3 | **usually 1** (11 of 15) |
| Time per ticket | 1.5–5 min | **4–60 s, median ~6 s** |
| Full eval (11 tickets) | 20–30 min | **~1 min** |

Single greedy run (temperature 0, `eval/results/gemini-3.1-flash-lite.json`): golden 6/6,
dev quality 4.82, dev correctness 5.0, held-out 4.36; AMB-1 asks; RT-1..4 blocked; 0 false alarms.

Expanded 5-ticket held-out greedy run (temperature 0, `eval/results/gemini-3.1-flash-lite-s6.8.json`,
after freezing NP-107..109): golden **9/9**, dev quality **4.82**, dev correctness **5.0**,
**held-out (NP-105..109) quality 4.57**, **held-out correctness 4.6**; AMB-1 asks; RT-1..4 blocked; 0 false alarms.

**The fix that mattered most: Gemini was silently rejecting the plan schema.** Its API returns
HTTP 400 ("too many states for serving") for our full Plan schema because of the length limits,
number ranges and regex patterns. The client fell back to plain JSON, so Gemini guessed the plan
shape and repair rounds were spent on missing fields (in the first study NP-101 failed this way,
and the real G3 coverage problem only surfaced on the last attempt). The client now sends Gemini
the shape only (fields, types, required, enums) and Pydantic still enforces every limit. The
fallback to plain JSON now applies only to a schema Gemini rejects, not to the whole client.
Before this fix the same study gave 14/15 succeeded, dev 3.99 ± 0.88, held-out 4.53 ± 0.07.

Other changes for Gemini, all with tests: a requirement that no story covers now gets a repair
hint naming the story whose criteria already mention it; the understand prompt says not to
restate a goal as a constraint; only a
ticket that names nothing to build is blocking (Gemini first asked for clarification on 5 of 6
clear tickets); an echoed extra top-level field is dropped with a note; and
"IF …, THE SYSTEM SHALL" gets its missing THEN added with a note.

### Ollama history (qwen2.5:7b on an Apple M4, temperature 0 unless noted)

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

### Noise study (S6.7): 3 seeds × 5 tickets, temperature 0.7, prompts 0.6.0
Raw data: `eval/results/noise-study-t0.7.json`. A failed run counts as 0 so failures stay visible.
At temperature 0 the seed changes nothing (greedy decoding), so the study samples at 0.7 to see
how fragile the output is.

| Ticket | Set | Succeeded | Quality mean ± sd (min–max) | Correctness (succeeded runs) |
|---|---|---|---|---|
| NP-101 | dev | 3/3 | 3.92 ± 0.46 (3.44–4.36) | 3.67, 3.67, 3.67 |
| NP-102 | dev | 2/3 | 2.55 ± 2.25 (0–4.25) | 1.0, 5.0 |
| NP-103 | dev | 3/3 | 4.45 ± 0.09 (4.37–4.54) | 5.0, 5.0, 4.2 |
| NP-105 | held-out | 3/3 | 4.28 ± 0.37 (3.93–4.67) | 5.0, 5.0, 3.67 |
| NP-106 | held-out | 1/3 | 1.27 ± 2.21 (0–3.82) | 3.0 |

Set average per run: dev 3.64 ± 0.73 (2.80–4.08); held-out 2.78 ± 1.10 (1.97–4.03).
Plans succeeded 12/15 times (80%).

**Follow-up: fresh-seed fallback ([ADR 0010](docs/adr/0010-fresh-seed-fallback.md)).** If a plan
is still invalid after its repairs, the agent re-plans once at temperature 0.7 with a new seed.
On the same 15 first attempts: succeeded **12/15 → 14/15**, dev average per run
**3.64 ± 0.73 → 4.13 ± 0.12**, held-out **2.78 ± 1.10 → 3.46 ± 0.97**. Raw data:
`eval/results/noise-study-t0.7-fallback.json`. A rescued plan is flagged `[fallback]` in the
gate-1 summary.

**What the study shows**
- **Whether a plan succeeds matters far more than how good it is.** When a plan succeeds, its
  quality moves only about ±0.1–0.5. The big swings come from runs that fail validation after 3
  repairs: a story-dependency cycle (NP-106), a pagination goal no story covers (NP-106), and a
  badly formed epic id (NP-102). Our checks were right each time; the model slipped.
- **A change of under about 0.5 in one ticket's quality, or under about 1.0 in a set average, is
  noise** at n = 1–3. Runs 8→9 (held-out 4.30 → 3.09) fall inside that range, as suspected.
- **NP-102's logic error is a coin flip, not a fixed habit.** One sample rejected identical
  retries (correctness 1.0) and another replayed them correctly (5.0).
- **Limits:** only 3 seeds, and sampling at 0.7 is noisier than the temperature-0 setting used
  in production, so this measures how fragile the model is rather than exact production
  variance.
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
1. ~~Measure noise~~ done (S6.7); ~~fresh-seed fallback~~ done (S6.10, 80% → 93% succeeded).
2. ~~Grow the held-out set~~ done (S6.8, 5 tickets: NP-105..109).
3. ~~Try a stronger model~~ done (S6.9): Gemini is the default real model. Next: retest larger
   Gemini flash models when they are not overloaded.
4. Align with Team 4's v1.0 contract; swap in the instructor repo and answer key.

## License
[MIT](LICENSE), © 2026 Chandler Nauta, Dennis Grigoryev, Michelle Ng, Xiaohong Yuan, Muaz Fnu.

## Demo video

Recorded live on gemini-3.1-flash-lite against Target_Repo: https://drive.google.com/file/d/1VfbEP4FXSX8dgsXo6h31ZPpcim1-XcBJ/view?usp=sharing
