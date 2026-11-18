# Plan-Quality Rubric (Team 1 metric)

Implemented in `eval/rubric.py`; run with `python -m eval.run_eval`. Each criterion is scored
1–5 (linear from 0 % → 1 to 100 % → 5). The overall score is the mean.

| Criterion | What is measured | 5 looks like |
|---|---|---|
| **Coverage** | Share of answer-key concepts (`fixtures/eval_keys/<ticket>.json`) found in the plan | Every domain rule, boundary and risk in the key is addressed |
| **Testability** | Share of acceptance criteria that are valid EARS *and* contain a concrete value (status code, amount, field) | Every criterion could become a test as written |
| **Story size** | Share of stories ≤ 5 points with 1–4 tasks | No story needs splitting |
| **Estimate realism** | Fibonacci points; rationale ≥ 4 words; total points within the key's range; every task has a test | All four checks pass |

## Honest limits
- The answer keys are written by Team 1, not the instructor. Replace them with the instructor's key
  when one is provided (brief Appendix A mentions it).
- Keyword coverage can be fooled by a plan that mentions a concept without handling it. A human
  reviewer spot-checks 1 in 3 plans per sprint and records disagreements in the sprint review notes.
- Scores on the **mock** LLM measure the hand-written reference plans, not the agent. Only report
  Ollama (or replayed Ollama) runs as agent metrics.
