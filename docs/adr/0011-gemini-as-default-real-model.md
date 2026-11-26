# ADR 0011: Gemini free API as the default real model; Ollama as offline backup

- Status: accepted (Sprint 2). Supersedes the "real model" part of ADR 0002.

## Context
On Ollama qwen2.5:7b a ticket takes 1.5–5 minutes, a full eval 20–30 minutes, and held-out
quality averaged 3.46 ± 0.97 over 3 seeds. In a multi-agent pipeline the agents run in sequence,
so this speed would make every end-to-end run take tens of minutes.

## Decision
- `PLANNER_LLM=gemini` calls the Gemini REST API (`generateContent`) with httpx; no SDK.
- The key comes from `GEMINI_API_KEY` in the environment or a git-ignored `.env`. It goes in the
  `x-goog-api-key` header (never the URL) and never appears in errors or logs.
- Default model `gemini-3.1-flash-lite`: when tested, the 2.5 models were closed to new keys and
  the larger flash models returned HTTP 503 (overloaded). `PLANNER_GEMINI_MODEL` overrides it.
- 429 and 5xx replies are retried, waiting as long as the API suggests (at most 90 s each).
- Structured output via `responseJsonSchema`, sending the schema's shape only: `$ref`s inlined
  and length limits, numeric bounds and regex patterns removed. The full Plan schema is rejected
  with HTTP 400 "too many states for serving". Pydantic still enforces every limit. If the API
  rejects a schema anyway, that one schema falls back to plain JSON mode.
- Tests and CI never call the API (mock LLM). Real replies are recorded for `replay`.
- Ollama stays as the offline, private backup. `mock` stays the default for tests.

## Measured (5 tickets × 3 seeds, temperature 0.7, fallback on)
Plans succeeded 15/15 (Gemini) vs 14/15 (Ollama). Held-out average 4.41 ± 0.14 vs 3.46 ± 0.97;
usually 1 attempt per plan; median ~6 s per ticket vs 1.5–5 min. See README for the table.
A first version without the simplified schema silently ran in plain JSON mode: 14/15, with
repairs spent on missing fields.

## Consequences
- Needs internet and a key, and the free tier has rate limits that change over time.
- Free-tier prompts may be used by Google to improve its products, so send only fictional data.
- The hosted model can change without notice, so record the model name with every result (the
  result envelope already includes it).
- Prompts are now tuned for Gemini too. Changing the understand prompt (0.7.1) to stop
  over-blocking also applies to Ollama; the A-VAGUE-TICKET backstop still catches vague tickets
  on both models.
