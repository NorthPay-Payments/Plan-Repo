# ADR 0007: Requirement coverage is enforced; criterion testability is a reviewer warning

- Status: accepted (Sprint 2), based on measured Ollama runs (qwen2.5:7b)

## Context
Plan quality was 3.73/5 against a 4.0 target. The weakest rubric parts were coverage (2.4) and
testability (2.5). The analysis stage found the right constraints, but the plan stage dropped them.

## What we tried (measured)
| Rule set | Valid plans | Avg quality |
|---|---|---|
| No coverage or testability rules | 4/4 | 3.73 |
| Coverage + testability both **errors** | 2/4 | 4.04 (2 plans only) |
| Coverage error + testability **warning** | 4/4 | 3.88 |

With testability as an error, the model could not rewrite vague criteria ("SHALL reject the refund")
in 3 repair attempts, so whole plans were lost.

## Decision
- Each story lists the analysis requirement IDs it `covers` (G1, C2, …; required, at least 1).
  An uncovered requirement is an **error** and triggers a repair. The model reliably fixes this.
- A criterion with no concrete anchor (status code, number, path, field, header) is a **warning**,
  shown under "Validator warnings" in the gate-1 summary.

## Why
Errors are for defects a repair loop can fix and that make a plan unusable. Vague wording is a
review comment: the human at gate 1 can fix it in seconds, and the rubric still scores it down,
so the metric stays honest.

## Related robustness fixes from the same runs
- Schema list caps (`maxItems`) stop runaway generation (seen: `depends_on` counting
  `S1.1.1 … S1.1.140`). Ollama enforces `maxItems` but not regex `pattern`.
- Ollama `num_predict` cap (4096) fails fast instead of hitting the 10-minute HTTP timeout.
- Invented dependency ids are dropped in code (`normalize_dependencies`), with a note for the
  reviewer.

## Limitation found after the decision
`covers` is self-reported by the model. In run 6 the NP-103 plan listed C1 ("append-only") in
`covers` but proposed overwriting old entries. The rule raises coverage of *topics*, not correctness;
correctness still depends on the gate-1 reviewer.
