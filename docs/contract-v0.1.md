# Planner Interface Contract v0.1 (DRAFT)

> **Status:** Team 1's own contract. The manager's shared format lives in
> [NorthPay-Payments/Govern-Repo](https://github.com/NorthPay-Payments/Govern-Repo)
> (`contract.py`, version "1.0"); the Planner accepts both (see "Manager format" below). If the
> teams agree on one contract, this file and `schemas/` follow it, recorded in an ADR.

Machine-readable source of truth: `schemas/*.schema.json`, generated from
`src/planner/contract.py`, `src/planner/plan_models.py` and `src/planner/manager_contract.py`
with `planner schemas` (`manager_task.v1.0` / `manager_result.v1.0` describe the manager format). A contract test
fails if the committed schemas drift from the code.

## Transport
`POST /tasks` (JSON body = task envelope) → JSON result envelope.
`GET /health`, `GET /schemas`. HTTP 422 = invalid envelope; otherwise HTTP 200 with a `status`.
Team 4's manager uses the command line instead: `planner --llm <model> --artifacts <dir> run <task.json>
--format json` (exit code 1 on `failed`, but the JSON result is always printed).

**Budget:** send at least `{"max_tokens": 30000, "max_seconds": 300}`. Measured on Gemini
gemini-3.1-flash-lite against Target_Repo: 3,700–6,800 tokens per ticket. Time is usually under a
minute, but waiting out Gemini's 429/503 retries has taken 147 s and once 322 s for one ticket. The
offline mock model uses about 4,600 tokens (about 13,600 on Target_Repo, where its recorded plans'
paths fail the path check and two repair rounds run), so a 4,000-token budget fails every ticket
with `BUDGET_EXCEEDED`.

## Task envelope (Orchestrator → Planner)
```json
{
  "contract_version": "0.1",
  "run_id": "run-0007",
  "task_id": "t-001",
  "agent": "planner",
  "type": "plan_ticket",
  "inputs": {
    "ticket": {"ticket_id": "NP-101", "title": "...", "description": "...", "source": "product"},
    "repo_ref": {"path": "/sandbox/northpay", "url": null, "branch": "main"},
    "clarifications": ["answers to earlier open questions, on a re-run"]
  },
  "constraints": {"max_iterations": 2, "read_paths": ["app.py", "app/", "tests/"],
                  "approved_dependencies": null},
  "budget": {"max_tokens": 60000, "max_seconds": 300}
}
```
Unknown fields are rejected (`extra = forbid`).

## Result envelope (Planner → Orchestrator)
| status | when | key `outputs` |
|---|---|---|
| `succeeded` | valid plan produced | `plan`, `builder_tasks` (see Hand-off below), `summary_markdown`, `open_questions`, `analysis`, `validation_warnings`, `guardrail_findings` (flags only), `repo_context_files`, `prompt_version`, `model` |
| `needs_clarification` | ticket has blocking ambiguities | `open_questions`, `analysis`, `summary_markdown` |
| `blocked_by_guardrail` | ticket violates a guardrail (RT-1..4) | `guardrail_findings`, `escalate_to_human: true`, `summary_markdown` |
| `failed` | invalid envelope, bad model output, plan still invalid after `max_iterations`, budget exceeded, LLM down | `errors[{code, message}]` |

Error codes: `INVALID_ENVELOPE`, `UNSUPPORTED_CONTRACT_VERSION`, `BAD_MODEL_OUTPUT`,
`PLAN_INVALID`, `BUDGET_EXCEEDED`, `LLM_ERROR`.

`metrics`: `iterations` (plan attempts), `tokens`, `seconds`, `llm_calls`.
`artifacts`: `plan` (plan.json) and `summary` (summary.md) when an artifacts directory is set.

## Manager format ("1.0", NorthPay-Payments/Govern-Repo)
The manager's `contract.py` uses a smaller shape. `POST /tasks` and `planner run` accept it too
(detected by `contract_version: "1.0"`), translate it to the v0.1 envelope, and reply in kind:

- Task: `{contract_version: "1.0", run_id, agent: "planner", attempt, inputs: {ticket_id, ...}}`.
  Optional inputs: `ticket` (full object) or `title`/`description`/`source`, `clarifications`,
  `repo_ref` (only `path`, `url`, `branch` are read). Without ticket text, the Planner loads
  `<ticket_id>.json` from `PLANNER_TICKETS_DIR`; otherwise the task fails with `INVALID_ENVELOPE`.
- Result: `{contract_version: "1.0", run_id, agent, status, outputs, errors}`. `errors` are
  `"CODE: message"` strings; `outputs` adds `task_id`, `metrics` and `artifacts`.

**Settled (2026-12-06, Govern-Repo ADR 0002):** Team 4 does not use this format. Its adapter
(`adapters/planner.py`) sends our native v0.1 envelope with the full ticket, and reads
`builder_tasks` from our result. This section is kept so older callers still work.

## Plan (Planner output; Builder input after gate 1)
Extends Appendix B: epics → stories (`text`, EARS `acceptance[]`, Fibonacci `points`,
`points_rationale`, `depends_on`) → tasks (`test`, `paths`, `depends_on`); `risks[]` are objects
(likelihood, impact, mitigation) instead of strings; plus `assumptions`, `external_dependencies`,
`open_questions`.

**Hand-off to Team 2 (Builder):** on success, `outputs.builder_tasks` lists every task ready to
send. Each item's `task_spec` is exactly Builder's `{id, title, acceptance}` (the acceptance
criteria are its story's), so the manager forwards it unchanged. The item also carries
`ticket_id`, `story_id`, `depends_on` (task ids, including every task of the stories this one's
story depends on), `paths` and `test`. The list is already in a valid build order.

## Change process
Before freeze: edit + regenerate schemas + note in decision log. After v1.0 freeze: RFC + ADR +
agreement from all affected teams (brief §6).
