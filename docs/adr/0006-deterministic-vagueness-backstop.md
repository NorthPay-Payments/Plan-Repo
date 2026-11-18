# ADR 0006: Deterministic vagueness backstop instead of a stricter prompt

- Status: accepted (Sprint 2), based on measured Ollama runs

## Context
On qwen2.5:7b, AMB-1 ("Make refunds better") produced a made-up plan. The model asked the right
questions but marked them non-blocking ("Assuming the issues are known…").

## Options tried
1. **Stricter understand prompt** (prompts 0.3.0). Measured result: AMB-1 fixed, but NP-101 and NP-104
   were also sent back for clarification, and golden success fell from 4/4 to 1/4.
2. **Deterministic backstop** (`planner/vagueness.py`). If the ticket asks for a vague improvement
   ("improve", "better", "unhappy with…") and contains no concrete anchor (endpoint, HTTP method,
   number, identifier, quoted name, or named feature), force `needs_clarification` using the model's
   own questions. The check is skipped once a human has supplied clarifications.

## Decision
Option 2, with the prompt reverted to the 0.2.0 wording. Measured result: 4/4 golden, AMB-1 asks
questions, 0 false alarms.

## Consequences
+ Predictable and unit-tested (a test replays the exact model failure).
− It is a heuristic. A vague ticket containing a concrete-sounding word (e.g. "improve the
  dashboard") passes to the model. The gate-1 human and the eval harness remain the safety net.
