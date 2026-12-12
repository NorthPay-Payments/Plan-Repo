Write the plan for ticket {{TICKET_ID}}.

Ticket analysis (already extracted):
{{ANALYSIS}}

COVERAGE RULE: every requirement ID above (G1, G2, C1, ...) must appear in the "covers" list of
at least one story, and that story must have an acceptance criterion that tests it. A plan that
leaves any ID uncovered is rejected.

Read-only repository context (current code). Look for gaps that this ticket depends on, such as
money stored as float, missing locking, missing persistence or missing tests:
{{REPO_CONTEXT}}

Team engineering conventions that apply to this ticket. Follow them; they override your own
defaults. Turn each relevant rule into acceptance criteria with the exact codes and fields named:
{{CONVENTIONS}}

Approved dependencies: {{ALLOWED_DEPS}}

How to plan:
- Split the work into 2-5 stories. A typical split: (a) any data-model or foundation change the
  feature needs, including fixes for gaps you see in the repository context; (b) the main
  behaviour; (c) error, boundary and concurrency handling or visibility of the result. Each
  constraint and goal in the analysis must be covered by at least one acceptance criterion.
- Story "title": 3-8 words. Story "text" MUST be:
  "As a <role>, I want <capability> so that <benefit>."
- Each story has 2-5 acceptance criteria in EARS form:
  "WHEN <trigger>, THE SYSTEM SHALL <response>"            (normal behaviour)
  "IF <error or invalid input>, THEN THE SYSTEM SHALL <response>"  (errors: always use IF..THEN)
  "WHILE <state>, THE SYSTEM SHALL <response>"             (behaviour during a state)
  "WHERE <optional feature is enabled>, THE SYSTEM SHALL <response>" (optional features only)
  "THE SYSTEM SHALL <response>"                            (always true)
  Make every criterion testable: it MUST name something a test can check, such as an HTTP status
  code (422), an exact amount (50000 cents), a field (refunded_amount), a path (/refunds) or a
  header (Idempotency-Key). "in a secure manner" or "an appropriate error" is rejected.
  Include the boundary: the exact limit (accepted or rejected?) and one unit past it.
  Every criterion must be checkable by one HTTP request at a time to the running app, from what
  the response shows (status code, response field, header). Put locks, race conditions, time
  limits (hours, expiry) and failures of internal writes in risks or assumptions, never in
  acceptance criteria: the Tester cannot race requests, wait hours or make storage fail. State
  the API does not return (how a value is stored, a log with no endpoint to read it) is a task
  detail, not a criterion; if the ticket needs it checked, add a criterion for the GET endpoint
  that returns it. Plan only what the ticket asks for: no extra features from other tickets,
  and no change to how existing endpoints already behave (their existing tests must still pass).
- points: 1, 2, 3, 5 or 8 (never more than 8; split instead) with a points_rationale sentence
  explaining the size.
- Exactly 1 task per story: the Builder gets the story's whole acceptance list for each task, so
  a story is one build step. If the work needs several steps, make several small stories and
  order them with depends_on. The task has a "test" field saying how it is verified
  and the likely "paths". Use depends_on for order (story ids for stories, task ids for tasks).
  Each task puts its tests in its own new test file (e.g. tests/test_refund_limits.py); a later
  task never edits a test file an earlier task created.
- "paths" must be files listed in the repository context, or new files inside folders that
  already exist there. Build on the code as it is: do not invent new packages, frameworks,
  databases or migrations the repository does not have. If the code keeps data in memory, plan
  for that (and name persistence as a risk or assumption, not a task).
- IDs: epics E1, E2...; stories S1.1, S1.2... (prefix = epic number); tasks T1.1.1, T1.1.2...
- risks[]: id R1..., description, likelihood/impact (low|medium|high), mitigation. Include
  money-accuracy, concurrency and security risks where relevant.
- assumptions[]: what you assumed for non-blocking ambiguities.
- open_questions[]: questions for the human reviewer at the plan-approval gate.
- external_dependencies[]: things other teams or systems must provide.

Example of ONE well-formed story (for a different feature, partial capture; do not copy it):
{"id": "S1.2", "title": "Capture part of an authorization",
 "text": "As a merchant, I want to capture less than the authorized amount so that I only charge for items shipped.",
 "acceptance": [
   "WHEN POST /payments/{id}/capture has amount <= authorized amount, THE SYSTEM SHALL return 200 with captured_amount set to that amount",
   "WHEN amount equals the authorized amount exactly, THE SYSTEM SHALL accept it",
   "IF amount exceeds the authorized amount by 1 cent or more, THEN THE SYSTEM SHALL return 422",
   "IF the payment status is not authorized, THEN THE SYSTEM SHALL return 409"],
 "points": 3, "points_rationale": "Extends an existing endpoint; most effort is boundary tests.",
 "tasks": [{"id": "T1.2.1", "title": "Accept partial amount in capture", "description": "",
            "test": "API tests for 200, 409, 422 and the exact-amount boundary",
            "paths": ["app/main.py", "tests/test_capture.py"], "depends_on": []}],
 "depends_on": ["S1.1"], "covers": ["G1", "C2"]}

Return JSON with keys: ticket_id, summary, assumptions, epics, risks, external_dependencies,
open_questions.
