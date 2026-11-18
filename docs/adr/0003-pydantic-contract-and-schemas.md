# ADR 0003: Pydantic models as the contract source, JSON Schema as the published artifact

- Status: accepted (Sprint 0); to be superseded by Team 4's registry at v1.0

## Context
No contract existed when Team 1 started. Teams may use different languages and frameworks.

## Decision
Define envelopes and the Plan in Pydantic v2 (`extra="forbid"`). Export JSON Schema to `schemas/`
with `planner schemas`. A contract test fails if the committed schema drifts from the code. Shapes
follow Appendix B; the Plan's `risks` are objects rather than strings (proposed change, see
`docs/contract-v0.1.md`).

## Consequences
+ One source of truth, validation for free, language-neutral schema for other teams.
− Other teams must not hand-edit the schema files; changes go through Team 1 code until Team 4
  takes ownership.
