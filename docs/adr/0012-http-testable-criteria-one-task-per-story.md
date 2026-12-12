# ADR 0012: Acceptance criteria must be HTTP-testable; one task per story

- Status: accepted (Dec 11, prompts 0.9.0)

## Context
On Dec 11 we ran NP-101, NP-102 and NP-103 through Team 4's manager with every agent real and on
live Gemini: our Planner, Team 2's Builder and Team 3's Tester (inside a Linux container, because
the Tester runs generated tests only in a network-isolated `unshare` sandbox). With prompts 0.8.0
no ticket reached `done` without a reviewer's notes. The Tester checks each criterion by sending
one HTTP request at a time to the running app, and stopped with `untestable_criterion` on:
- a per-payment lock and concurrent or in-flight requests (NP-101, NP-102);
- a 24-hour key expiry and a SHA-256 body comparison (NP-102);
- "IF the audit write fails, THEN return 500" and an audit log no endpoint returns (NP-103).

Most came from our own team conventions (`knowledge/payments_conventions.md`). A second problem:
Team 4 hands every task its story's whole acceptance list, so with two tasks per story the first
was tested on criteria only the second built, and second tasks often had empty diffs.

## Decision
- `validators.check_http_testable` flags criteria about locks, races or in-flight requests, time
  passing (hours, expiry, TTL), hashing (unless a header is named), audit entries without an
  endpoint or status code, and failures of the server's own storage. Like invented paths, it
  sends the plan back for repair; if the last repair cannot fix it, the plan is kept and the
  criterion is flagged `UNRESOLVED` for the gate-1 reviewer.
- The rules themselves stay in the plan as risks, assumptions or task details. The conventions
  and the plan prompt say so, read audit entries via `GET /audit-log`, forbid changing an
  existing endpoint's status code, and give each task its own new test file.
- `validators.merge_tasks_per_story` merges a story's tasks into one build step (paths, tests and
  dependencies kept). The prompt asks for one task per story.
- The NP-102 answer key no longer requires a "concurrent / in-flight" criterion: no
  single-request test can check it. Concurrency is still scored as a concept (risks count).

## Consequences
- Live Gemini on Target_Repo: 14/14 behaving as expected, quality 4.52 / held-out 4.56 (0.8.0:
  4.58 / 4.51, within run-to-run noise), 0 untestable criteria left after repair.
- End to end with no reviewer notes: NP-101 reached `done` in 2 of 3 runs and NP-102 once (both
  never did before). Remaining stops were mostly in the Builder (token budget, retry limit,
  invalid model JSON, the auth-change guardrail on NP-103) and the Tester (80 % changed-line
  coverage bar); see README "All four teams' agents together".
- Regex checks miss new wordings ("in progress" slipped through once and was added); the prompt
  rule is the first line of defence and the check is the backstop.
