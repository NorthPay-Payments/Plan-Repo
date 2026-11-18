# ADR 0001: Plain Python pipeline instead of an agent framework

- Status: accepted (Sprint 1)
- Deciders: Team 1 Tech Lead

## Context
The Planner is a fixed sequence (guard → understand → clarify? → repo context → plan →
validate/repair). The brief allows any framework because the interface is a contract.

## Options
1. **LangGraph**: explicit graph, checkpointing, good resume keyword. Adds a dependency, and its
   state model overlaps with Team 4's orchestrator.
2. **CrewAI / AutoGen**: multi-agent role play inside one agent. The Planner does not need several
   agents, and these make control flow and tests harder to read.
3. **Plain Python** with Pydantic models: control flow is ordinary code; each stage is unit-testable
   with a mock LLM.

## Decision
Option 3. Deterministic code owns control flow, guardrails and validation. The LLM only drafts
content.

## Consequences
+ Small, readable, 100 % offline tests. + No framework lock-in for Team 4.
− No built-in checkpointing (not needed: one Planner run takes seconds to a few minutes).
Revisit if the Planner gains branching tool-use loops; LangGraph would then be the first choice.
