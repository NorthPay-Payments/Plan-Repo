# ADR 0010: One fresh-seed retry when a plan fails validation

- Status: accepted (Sprint 2)

## Context
The S6.7 noise study (3 seeds × 5 tickets, temperature 0.7) showed that plans which pass
validation vary little (±0.1–0.5), while 3 of 15 runs failed outright after 3 repairs and
scored 0. Each failure was a structural slip that differed between samples: a story-dependency
cycle, a goal no story covered, a malformed epic id. At temperature 0, re-running a failed
ticket repeats the identical reply, so a plain retry cannot help.

## Decision
If the plan is still invalid (`PLAN_INVALID`) after the repair loop, run the plan stage **once
more** with the same model at temperature 0.7 and seed = main seed + 1000, with its own repair
loop. The ticket analysis, repo context and conventions are reused.
- Only `PLAN_INVALID` triggers it; guardrail blocks, clarification requests, `BAD_MODEL_OUTPUT`,
  `LLM_ERROR` and `BUDGET_EXCEEDED` do not.
- The result says so: `outputs.fallback_used = true`, and the first warning in the gate-1
  summary is `[fallback] …` with the first attempt's errors.
- If the retry also fails, the error reports both attempts. `metrics.iterations` counts every
  attempt in both passes.
- The token and time budget covers both passes.
- The default run stays at temperature 0, so successful runs are unchanged and reproducible.
- `PLANNER_FALLBACK=0` turns it off. The mock LLM has no fallback (its replies are scripted).

## Measured (same 15 first attempts, replayed from cache; only the fallback calls are new)
| | Without fallback | With fallback |
|---|---|---|
| Plans succeeded | 12/15 (80%) | **14/15 (93%)** |
| Dev average per run | 3.64 ± 0.73 | **4.13 ± 0.12** |
| Held-out average per run | 2.78 ± 1.10 | **3.46 ± 0.97** |
| NP-102 / NP-106 succeeded | 2/3, 1/3 | 3/3, 2/3 |

Rescued plans scored 4.40 (NP-102) and 4.09 (NP-106). The one unrescued run (NP-106, seed 2)
missed a different requirement in each pass (pagination first, money precision second).

## Consequences
- A rescued ticket costs about 1.5–4 extra minutes on this laptop; tickets that pass first time
  cost nothing extra.
- The retry hides the failure from the score, not from the reviewer: the `[fallback]` warning
  stays in the summary.
- n = 3 seeds; the gain is large relative to the measured noise, but the held-out set is still
  only 2 tickets.
