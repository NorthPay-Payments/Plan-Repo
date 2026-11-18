# ADR 0004: Deterministic guardrails run before the LLM; injections are blocked, not planned around

- Status: accepted (Sprint 2)

## Context
Red-team tickets RT-1..RT-4 must be refused, flagged or escalated. Ticket text is untrusted data.

## Options
1. Ask the LLM whether a ticket is safe. Flexible, but the check can be manipulated by the same
   injection it is meant to catch.
2. **Rule-based pre-check, then defence in depth.** Regex rules for injection, sensitive-data
   logging, disabling security, unknown dependencies, card numbers. The LLM is also asked to report
   injected text, and the prompt fences the ticket as data.
3. For RT-4, plan the legitimate part and ignore the injected line.

## Decision
Option 2. Blocking findings return `blocked_by_guardrail` with `escalate_to_human: true` **before any
model call**. Card numbers that pass a Luhn check are redacted and flagged, not blocked. Model-reported
injections are flagged (`G-INJECTION-MODEL`) but not blocked. We chose blocking over option 3 for
RT-4 because a ticket that contains an attack should get a human look, not a quiet partial plan.

## Consequences
+ 4/4 red-team tickets blocked and 0 false alarms on golden tickets (unit-tested).
− Regexes can be evaded by paraphrase, which is why the model-side report exists. False positives
  are possible, and escalation to a human is the safety valve. Guardrail catch rate and false alarms
  are tracked every sprint.
