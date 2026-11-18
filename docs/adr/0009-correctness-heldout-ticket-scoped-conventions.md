# ADR 0009: Logic checks, a held-out set, and ticket-scoped executable conventions

- Status: accepted (Sprint 2)

## Context
Run 7 scored 4.41, but (a) the rubric checked topics, not logic: NP-102 scored 4.50 while
specifying that identical retries are rejected; (b) the conventions mirrored the dev answer keys,
so the score was partly self-graded.

## Decisions
1. **Rubric correctness criterion**: per-ticket `require` / `forbid` regex checks over acceptance
   criteria. Re-scoring run 7 with it: 4.41 → 4.20.
2. **Held-out tickets** NP-105, NP-106: keys committed (`6e99e26`) before any model run, with no
   conventions section targeting them. Reported separately.
3. **Executable conventions**: `check:` lines in `knowledge/*.md`. Violations trigger a repair
   quoting a ready-made EARS sentence. If a violation survives the last attempt, the plan is kept
   with an `UNRESOLVED` warning for the gate-1 reviewer (structural errors still fail the plan).
4. **Conventions are selected from ticket text (+ human clarifications) only.** Run 8 selected
   them using the model's analysis too; the NP-101 analysis mentioned "idempotency" and
   "auditability", which pulled in unrelated checks, used up every repair, and dropped quality
   from 4.43 to 3.48. A model must not be able to widen its own scope.

## Measured
| | Run 8 | Run 9 |
|---|---|---|
| Golden valid | 5/6 | 5/6 |
| Dev quality / correctness | 3.84 / 3.33 | 4.20 / 3.44 |
| Held-out quality | 4.30 | 3.09 (one format failure) |

## Consequences
+ Scores are now honest: logic errors cost points, and there is an unseen-ticket number.
+ Logic errors that the model cannot fix are surfaced, not hidden.
− With 2–3 tickets and one run each, run-to-run noise (±1 point on held-out) exceeds the effect of
  most changes. Further tuning without repeated runs would be chasing noise.
