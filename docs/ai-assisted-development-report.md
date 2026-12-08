# AI-Assisted Development Report: Team 1 (Planner)

> **Status: evidence filled in, reflections still to write.** Every fact below comes from
> `AI_LOG.md`, the git history, `eval/results/` or the README, and names its source. The parts
> marked **✍ Team to write** must be the team's own words (brief §9: about 5–7 pages; an AI may
> help organise, never write, your reflections). Delete this note when done.
>
> Team 1: Chandler Nauta, Dennis Grigoryev, Michelle Ng, Xiaohong Yuan.

Two layers of AI, kept separate as the brief asks:

- **AI as our tool:** the assistants we used to plan, design, build and test (this report).
- **AI as our product:** the model running inside the Planner (Ollama qwen2.5:7b, then Gemini
  gemini-3.1-flash-lite). It is described in the README and ADRs 0002 and 0011, and appears here
  only where its behaviour drove a change we made with an assistant.

## 1. Tool inventory and setup

| Tool | Mode | Used by | Used for | Cost | Log entries |
|---|---|---|---|---|---|
| Claude Code (Claude Opus 5.5) | agent mode in the desktop app | Chandler Nauta | planning, building, tests, debugging, eval design, integration, docs | course/personal plan | #1–25, #28 |
| Antigravity | agent mode, with a sub-agent code review | Xiaohong Yuan | held-out eval set (S6.8), guardrail tests, live eval | free | #26, #27 |
| Ollama qwen2.5:7b | local runtime model (product) | Planner | real plans Nov 17–19 | free, local (Apple M4) | #5–21 |
| Gemini gemini-3.1-flash-lite | free API (product) | Planner | real plans from Nov 25 | free tier | #22–23, #27–28 |

**Setup notes (facts):** the Gemini key lives only in a git-ignored `.env`; CI runs gitleaks on the
full history (10+ commits, no leaks found). Larger Gemini models were tried first: the 2.5 models
are closed to new keys and the larger flash models returned 503 (AI_LOG #22).

**✍ Team to write:** why these tools; what each teammate used; anything you tried and dropped.

## 2. Workflow by stage (one worked example each)

| Stage | Worked example (evidence) | Outcome |
|---|---|---|
| Planning | #1: asked the assistant to read the brief and propose a stack and plan. It proposed Python, Pydantic, FastAPI, a plain pipeline and Ollama + a mock LLM, plus clarifying questions. Each choice was checked against brief §4, §5 and Appendices B/C. | Modified: we chose a stand-in repo and drafted contract v0.1 because neither existed yet |
| Design | #4: the assistant drafted DFD L0/L1, the capability/technology views and the first 5 ADRs in Mermaid. Today there are 11 ADRs. | **Open:** #4 still says "TODO: check DFD balance and that diagrams match code" |
| Building | #2: the pipeline, guardrails, validators, repo search, LLM layer, service and CLI in one session; 100 tests and 97 % coverage at the end of day 1. | **Open:** #2 still says "TODO: note anything you changed" |
| Testing | #3: the assistant's own first rubric test was wrong (its fixture broke a schema length limit); the test run caught it. #26: a sub-agent review caught a too-narrow regex. | Tests grew 100 → 216 (README) |
| Evaluation | #17: the assistant pointed out the rubric checked topics, not logic, and that our score was self-graded; we added correctness checks and froze held-out answer keys before any model run. | Run 7 re-scored 4.41 → 4.20: the honest number was lower |
| Integration | #24–25: compared the other teams' repos with ours; found the Planner could not read the real app's `app.py` and added `builder_tasks` in the Builder's exact `task_spec` shape. | Team 4's adapter now consumes `builder_tasks` directly (Govern-Repo ADR 0002) |
| Documentation | README results tables, contract doc, this report's evidence. | Several wrong numbers were caught before commit (§4, D4) |

Orchestration is Team 4's stage; not applicable to Team 1.

**✍ Team to write:** for each stage, what working with the AI was actually like: where it saved
time, where it slowed you down, what you would do differently.

## 3. Prompt gallery (before and after)

These are the Planner's own prompts (`src/planner/prompts/`), changed with an assistant after a
measured failure. Versions before 0.6.0 predate the repo's first commit, so their "before" comes
from the AI log; 0.6.0 → 0.8.0 is in git (`git diff 77a22f3 101f216 -- src/planner/prompts/`).

| # | Problem observed (evidence) | Before | After | Measured result |
|---|---|---|---|---|
| P1 | First real plan for NP-101 had 1 story, missed the float-money gap and used WHERE for an error case (#5) | 0.1.0: no structure guidance | 0.2.0: story-split guidance, IF…THEN for errors, a boundary rule, one worked example on a *different* feature so the answer did not leak | Not measured on its own; the next full eval is #6 |
| P2 | The ambiguous ticket AMB-1 got a plan instead of questions (#6) | 0.2.0 | 0.3.0: stricter "blocking" rule | **Rejected:** only 1/4 golden tickets passed (#10). Reverted; a deterministic vagueness check in code (`vagueness.py`) does the job instead (ADR 0006) |
| P3 | A runaway `depends_on` list ("S1.1.1" … "S1.1.140") hit the 600 s timeout on every ticket (#12) | no list limits | schema `maxItems` and a 4,096-token output cap | Not measured on its own; next run is #13 |
| P4 | Plans left goals uncovered (#13) | `covers` optional, after the criteria | `covers` required and placed *before* the acceptance criteria | Not measured on its own; coverage errors were later made reviewer-visible (ADR 0007) |
| P5 | Gemini asked for clarification on 5 of 6 clear tickets (#22) | "blocking ONLY if a sensible plan cannot be written without the answer" | 0.7.x: "blocking ONLY if the ticket does not say WHAT to build", plus a list of things that are never blocking (status codes, field lists, retry policies…) | Golden 6/6 |
| P6 | NP-101 goal G3 never covered: the model restated a goal as a constraint, so coverage double-counted (#23) | 0.7.1 | 0.7.2: "Do not restate a goal as a constraint: each rule appears once" | 15/15 plans succeeded over 3 seeds |
| P7 | On the real app, 4 of 9 plans named files that do not exist and 3 added database migrations (#28) | 0.7.2: "the likely paths" | 0.8.0: paths must be existing files or new files in existing folders; plan around the code as it is; persistence is a risk, not a task | 0 of 9 invented paths, 0 migration tasks; quality 4.71 → 4.58 (within noise) |

Prompts we sent the *assistant* are summarised in the log's "Prompt" column (e.g. #12 "Improve
the planner so plan quality reaches 4", #23 "Can you fix the failure or is it a no go?").

**✍ Team to write:** pick at least 6 (from the table or your own sessions) and explain what you
learned about prompting from each, especially P2, which made things worse.

## 4. Verification and defects

Defects introduced or missed by AI, and how we caught them.

| # | Defect | How it was caught | Fix | Source |
|---|---|---|---|---|
| D1 | The assistant's first rubric test used a fixture that broke the schema's length limit, so the test itself was wrong | Running the test suite | Fixed the fixture | AI_LOG #3 |
| D2 | A progress update from the assistant said NP-103 had passed; it had inferred this from timing and never checked | Replaying the run and reading the result | Recorded in the log; the rule became "check, don't infer" | #14 |
| D3 | The fresh-seed fallback crashed: Python discards an `except … as e` variable after the block, and the AI-written code used it afterwards | The new tests written with the feature | Kept the exception in another variable | #21, commit 6ed8d67 |
| D4 | The assistant reported the test count wrongly three times (168, 170, 171; the real count was 167) | Running `pytest` and reading its summary | README corrected (commit 8982196) | session record |
| D5 | The AI-built Gemini client fell back to plain-JSON mode **silently** when the API rejected our schema (HTTP 400 "too many states"), so repair rounds were wasted on missing fields | Replaying a failed run and testing the schema by hand | Send Gemini a simplified schema; scope the fallback to the rejected schema; tests | #23, commit 4da349d |
| D6 | Conventions were retrieved using the model's own analysis, which mentioned idempotency on unrelated tickets and pulled in wrong rules | Tracing run 8's inputs | Retrieve from ticket text only, with a regression test | #18 |
| D7 | The rubric gave 4.71 to plans that named files the real app does not have; the rubric never checked paths | Replaying the plans and listing every path | Code outline, prompt rule and a path check | #28, commit 101f216 |
| D8 | A too-narrow ownership regex and a `\b` edge case in the held-out checks | Sub-agent code review | Broadened the regex; removed the trailing `\b` | #26 |

**Rejected AI suggestions (evidence that we checked, not just accepted):**
- The assistant's hypothesis that schema mode made Ollama slow was measured and was wrong
  (7.8 vs 8.1 tokens/s); kept schema mode (#8).
- Merging duplicate requirements by text similarity was measured and dropped: real duplicates
  scored 0.3–0.6, the same range as distinct pairs (#23).
- Prompt 0.3.0 (P2) was reverted after it lowered results.

**How we decide a test can fail:** the eval's held-out answer keys were frozen in git before any
model run (commit 6e99e26); failed runs count as 0 instead of being dropped (#20); red-team tickets
RT-1..4 must be blocked *before* the model is called (ADR 0004).

**✍ Team to write:** which AI output you trusted least and why; a defect you found yourselves.

## 5. Measured impact

All numbers are from `eval/results/*.json` or test runs; "estimate" marks anything that is not.

| Measure | Value | Source |
|---|---|---|
| Tests | 100 (day 1) → 216 (Dec 7), CI green with lint and secret scan | README, CI |
| Plan quality, held-out, Ollama → Gemini | 3.46 ± 0.97 → 4.41 ± 0.14 (5 tickets × 3 seeds) | `noise-study-*.json` |
| Plans that succeeded | Ollama 12/15 → 14/15 with the fallback; Gemini 15/15 | #21, #23 |
| Time per ticket | Ollama 1.5–5 min → Gemini median about 6 s | README |
| Real app (Target_Repo) | 14/14 tickets correct; invented paths 4/9 → 0/9 | #28 |
| Guardrails | RT-1..4 blocked 4/4, 0 false alarms on good tickets | every eval run |
| Run-to-run noise | a single ticket varies ±0.1–0.5; set averages ±0.7–1.1 | #20 (S6.7) |

**✍ Team to write (estimates, label them):** time saved or lost by using AI, and how you
estimated it (e.g. hours you think a task would have taken without it).

## 6. Lessons and guidelines for the next cohort

**✍ Team to write.** Questions the evidence above raises, to help you start:
- D2 and D4: the assistant stated results it had not checked. What rule did you adopt?
- D7: a high rubric score hid a real problem. How should next year's teams test their own metrics?
- P2 and the vagueness check: when should a rule live in code instead of a prompt?
- #19–20: prompt tuning was mostly measuring noise. When should a team stop tuning?
