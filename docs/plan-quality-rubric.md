# Plan-Quality Rubric (Team 1 metric)

Implemented in `eval/rubric.py`; run with `python -m eval.run_eval`. Each criterion is scored
1–5 (linear from 0 % → 1 to 100 % → 5). The overall score is the mean.

| Criterion | What is measured | 5 looks like |
|---|---|---|
| **Coverage** | Share of answer-key concepts (`fixtures/eval_keys/<ticket>.json`) found in the plan | Every domain rule, boundary and risk in the key is addressed |
| **Testability** | Share of acceptance criteria that are valid EARS *and* contain a concrete value (status code, amount, field) | Every criterion could become a test as written |
| **Story size** | Share of stories ≤ 5 points with 1–4 tasks | No story needs splitting |
| **Estimate realism** | Fibonacci points; rationale ≥ 4 words; total points within the key's range; every task has a test | All four checks pass |
| **Correctness** | Share of the key's `logic` checks passed. `require`: some criterion specifies the behaviour. `forbid`: no criterion specifies a wrong behaviour (unless negated) | The plan specifies the right behaviour and none of the known wrong ones |

Correctness was added after a real plan scored 4.50 on the first four criteria while specifying
that identical idempotent retries are *rejected* (the opposite of the ticket's intent).

## Dev set vs held-out set
| Set | Tickets | How the keys were made | Use |
|---|---|---|---|
| Dev | NP-101, NP-102, NP-103 | Written by the team while iterating on prompts and conventions | Track progress; expect optimism |
| Held-out | NP-105 (void), NP-106 (list payments) | Written and committed (`6e99e26`) **before** any real-model run; no conventions section targets them | The honest generalisation number |

## Honest limits
- All keys are written by Team 1, not the instructor. Swap in the instructor's key when provided.
- Regex logic checks catch the specific wrong behaviours we anticipated, not every possible error.
  A human reviewer spot-checks 1 in 3 plans per sprint and records disagreements.
- The executable conventions (`knowledge/*.md` `check:` lines) overlap the dev-set logic checks,
  so dev-set correctness is partly by construction. Use the held-out numbers when comparing.
- **Noise (S6.7, measured):** across 3 seeds at temperature 0.7, a succeeded plan's quality
  varies by about ±0.1–0.5, but 3 of 15 runs failed outright and scored 0, so set averages swing
  by about ±0.7–1.1. Compare configurations with `python -m eval.run_eval --seeds 1 2 3
  --temperature 0.7`, never with single runs.
- Scores on the **mock** LLM measure hand-written reference plans, not the agent.
