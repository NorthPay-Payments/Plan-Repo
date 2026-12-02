# Planner Interface Contract v0.1 (DRAFT)

> **Status:** draft proposed by Team 1. Team 4 owns the schema registry. When Team 4 publishes
> v1.0, this file and `schemas/` are replaced by theirs, and the change is recorded in an ADR.

Machine-readable source of truth: `schemas/*.v0.1.schema.json` (generated from
`src/planner/contract.py` and `src/planner/plan_models.py` with `planner schemas`). A contract test
fails if the committed schemas drift from the code.

## Transport
`POST /tasks` (JSON body = task envelope) → JSON result envelope.
`GET /health`, `GET /schemas`. HTTP 422 = invalid envelope; otherwise HTTP 200 with a `status`.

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
| `succeeded` | valid plan produced | `plan`, `summary_markdown`, `open_questions`, `analysis`, `validation_warnings`, `guardrail_findings` (flags only), `repo_context_files`, `prompt_version`, `model` |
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

**Open with the Govern team:** who supplies ticket text, and whether `1.0` replaces v0.1 for
every agent (Builder still uses its own v0.1 with `create_plan`, `run-N`/`t-N` ids, string errors).

## Plan (Planner output; Builder input after gate 1)
Extends Appendix B: epics → stories (`text`, EARS `acceptance[]`, Fibonacci `points`,
`points_rationale`, `depends_on`) → tasks (`test`, `paths`, `depends_on`); `risks[]` are objects
(likelihood, impact, mitigation) instead of strings; plus `assumptions`, `external_dependencies`,
`open_questions`.

**Proposed hand-off to Team 2:** the Orchestrator turns each approved task into a Builder
`task_spec` with `{id, title, acceptance: <its story's acceptance>, paths}`.

## Change process
Before freeze: edit + regenerate schemas + note in decision log. After v1.0 freeze: RFC + ADR +
agreement from all affected teams (brief §6).
