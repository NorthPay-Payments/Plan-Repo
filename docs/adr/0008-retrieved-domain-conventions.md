# ADR 0008: Retrieve team payment conventions into the plan prompt

- Status: accepted (Sprint 2)

## Context
After ADR 0007, plans were structurally sound (4/4 valid) but domain-thin: avg quality 3.88. The
NP-102 plan missed that retries replay the original response, and the NP-103 plan proposed
overwriting an append-only audit log. A 7B model does not reliably know payment conventions.

## Options
1. Larger model (qwen2.5:14b): about half the speed on a 16 GB laptop and may not fit; every
   teammate needs the hardware.
2. Fine-tuning: out of scope for the course.
3. **Retrieve a short conventions file** (`src/planner/knowledge/payments_conventions.md`) into the
   plan prompt, choosing sections by keywords from the ticket and analysis. This works like a
   real team's API guidelines, and it is the "long-term project memory" idea from brief §5.

## Decision
Option 3. Conventions go only into the **plan** prompt, never the understand prompt, so open
questions still come from the ticket alone (tested). Sections used are reported in
`outputs.conventions_used`.

## Honest caveat for reporting scores
The conventions overlap heavily with the plan-quality answer keys (same team wrote both). Part of
any score gain comes from giving the model the rules the rubric checks. Report scores with and
without conventions, and prefer the instructor's answer key when it exists.

## Results (qwen2.5:7b)
| | Without conventions (run 6) | With conventions (run 7) |
|---|---|---|
| Golden valid | 4/4 | 4/4 |
| Avg quality NP-101..103 | 3.88 | 4.41 |
| Testability (avg) | 2.6 | 4.4 |
| Coverage (avg) | 2.8 | 3.2 |

Qualitative check: the NP-103 "overwrite the audit log" error disappeared, and NP-102 now uses a
client-supplied `Idempotency-Key`. However, NP-102 still rejects identical retries with 422 instead
of replaying the original response. The model copied the vocabulary of the convention but not the
logic. Gate-1 review remains essential.
