# ADR 0005: Rule-based EARS/INVEST validation with a capped repair loop

- Status: accepted (Sprint 2)

## Context
LLM plans are often almost right: vague criteria, 13-point stories, broken dependency ids.

## Decision
After schema validation, `validators.py` checks story format ("As a… I want… so that…"), EARS
patterns, Fibonacci points ≤ 8, unique ids, dependency references and cycles. Errors are sent back
to the model in a repair prompt, up to `constraints.max_iterations` (default 2). If the plan is still
invalid, the result is `failed` with code `PLAN_INVALID`: the Planner stops and reports rather than
looping (mirrors the Builder's Done criterion).

## Consequences
+ Plans that reach gate 1 are structurally sound. + Iteration counts feed the evaluation metrics.
− Rules check form, not meaning; plan quality is still judged by the rubric and the human gate.
