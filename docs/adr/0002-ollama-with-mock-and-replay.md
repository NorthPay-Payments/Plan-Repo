# ADR 0002: Ollama local model, with mock and record/replay for tests

- Status: accepted (Sprint 1)

## Context
Brief §5 and Appendix C ask for cost awareness, a mock LLM for tests, record/replay, and a fallback.

## Options
1. Hosted free tier (e.g. Gemini). Strong models, but rate limits and an account per student.
2. **Ollama** local model. No cost, no rate limits, no data leaves the laptop. Weaker models and
   slower on CPU.
3. Paid API. Best quality, but costs money and is not required.

## Decision
Ollama (default `qwen2.5:7b`, set by `PLANNER_OLLAMA_MODEL`) behind a small `LLMClient` interface.
Ollama's JSON-schema `format` gives structured output. Tests use `MockLLM` (canned fixtures).
Real runs are recorded to `.llm_cache/` and can be replayed (`PLANNER_LLM=replay`) so evaluation is
repeatable. Temperature 0 and a fixed seed.

## Consequences
+ Zero cost, CI needs no network. + Adding a hosted provider = one new class.
− Local 7B models produce weaker plans; the validate/repair loop and rule checks compensate.
