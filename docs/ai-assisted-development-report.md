# AI-Assisted Development Report: Team 1 (Planner)

> Team 1: Chandler Nauta, Dennis Grigoryev, Michelle Ng, Xiaohong Yuan, Muaz Fnu.

Two layers of AI, kept separate as the brief asks:

- **AI as our tool:** the assistants we used to plan, design, build and test (this report).
- **AI as our product:** the model running inside the Planner (Ollama qwen2.5:7b, then Gemini
  gemini-3.1-flash-lite). It is described in the README and ADRs 0002 and 0011, and appears here
  only where its behaviour drove a change we made with an assistant.

## 1. Tool inventory and setup

| Tool | Mode | Used by | Used for | Cost | Log entries |
|---|---|---|---|---|---|
| Claude Code (Claude Opus 5.5) | agent mode in the desktop app | Chandler Nauta | planning, building, tests, debugging, eval design, integration, docs | personal plan | #1–25, #28–29 |
| Antigravity | agent mode, with a sub-agent code review | Xiaohong Yuan, Dennis Grigoryev, Michelle Ng | coding; held-out eval set (S6.8), guardrail tests, live eval, docs | free | #26–27, #30–33 |
| Ollama qwen2.5:7b | local runtime model (product) | Planner | real plans Nov 17–19 | free, local (Apple M4) | #5–21 |
| Gemini gemini-3.1-flash-lite | free API (product) | Planner | real plans from Nov 25 | free tier | #22–23, #27–28 |

**Setup notes (facts):** the Gemini key lives only in a git-ignored `.env`; CI runs the gitleaks CLI on the
full history on every push (22 commits as of Dec 8, no leaks found).


their own Antigravity sessions so the log matches the "Used by" column above. Larger Gemini models were tried first: the 2.5 models are closed to new keys and the larger flash models returned 503 (AI_LOG #22).

We chose Gemini because it was free, reliable and easy for everyone in the groups to set up. Chandler first used Ollama, before the decision was made with the other groups; Gemini scored higher, passed the tests, ran much faster and was far simpler to set up. Chandler used Claude Code, while the rest of the team used Antigravity for coding.

**Antigravity usage (Xiaohong Yuan):** I used Antigravity in agent mode on the free tier for expanding the held-out evaluation set (`NP-107..109` in S6.8), adding guardrail test coverage, running the live 14-ticket Gemini evaluation, and drafting the sprint retrospectives (`#26`, `#27`, `#30`). Having an agentic workflow inside the editor made it straightforward to keep new tickets, frozen answer keys, mock fixtures, and tests aligned, and delegating a separate sub-agent code review pass caught edge cases before merging.

**Antigravity usage (Michelle Ng):** I used Antigravity on the free tier to set up and export the GitHub Project board from docs/backlog.md, create the hierarchy and sprint velocity docs, redraw the burn-up chart, and clean up my `AI_LOG.md` entries (`#31`, `#32`). It saved time by drafting the epic and story text, giving step-by-step setup instructions, and organizing the docs. I still had to build the board myself, check the exports against docs/backlog.md, catch two mistakes (the wrong point total and S5.3's status), mark untracked sprint data as "not recorded", and note that the board was built retrospectively on Dec 9.

**Antigravity usage (Dennis Grigoryev):** I used Antigravity on the free tier to help summarize and provide more clarity on the technical details when working with Chandler and Xiaohong to help the other teams understand and digest more clearly the work we had done. Working on the `demo-script.md` & `resume-pack.md`, I used the agent to help outline the demonstrations' overall flow to make the presentation more digestible. `Contract-v0.1.md` was also added to antigravity to help explain and simplify the updates made for the other teams and to compare schemas. While the AI helped to save time (see `AI_LOG.md` entries `#34` & `#35`), any output still had to be manually verified as I would be helping to connect the information to the other groups through the meetings and verbal communications. The pacing suggested did not also work as well as thought to be intended and was used more as talking points, rather than as a strict rubric.  

## 2. Workflow by stage (one worked example each)

| Stage | Worked example (evidence) | Outcome |
|---|---|---|
| Planning | #1: asked the assistant to read the brief and propose a stack and plan. It proposed Python, Pydantic, FastAPI, a plain pipeline and Ollama + a mock LLM, plus clarifying questions. With this stage it was before we had a meeting with all the groups and served as a trial to see what stack I would recommend for the other groups. Each choice was checked against brief §4, §5 and Appendices B/C. | Modified: we chose a stand-in repo and drafted contract v0.1 because neither existed yet. It led to the first version of the agent, which we did later change the AI API to Gemini because it performed better. |
| Design | #4: the assistant drafted DFD L0/L1, the capability/technology views and the first 5 ADRs in Mermaid. Today there are 12 ADRs. | Checked Dec 8 (#29): Level 1 balances with Level 0, but five flows added to the code after #4 were missing (path check, convention checks, `builder_tasks`, vagueness backstop, fresh-seed retry). They are now drawn, and the labels name Gemini and Target_Repo. |
| Building | #2: the pipeline, guardrails, validators, repo search, LLM layer, service and CLI in one session; 100 tests and 97 % coverage at the end of day 1. | Accepted without hand edits. The scope was set first (a stand-in repo and draft contract, since neither existed). It had only run on a mock model; the first real Ollama runs exposed weak plans and led to the changes in #5–#14 |
| Testing | #3: the assistant's own first rubric test was wrong (its fixture broke a schema length limit); the test run caught it. #26: a sub-agent review caught a too-narrow regex. | Tests grew 100 → 221 (README) |
| Evaluation | #17: the assistant pointed out the rubric checked topics, not logic, and that our score was self-graded; we added correctness checks and froze held-out answer keys before any model run. | Run 7 re-scored 4.41 → 4.20: the honest number was lower |
| Integration | #24–25: compared the other teams' repos with ours; found the Planner could not read the real app's `app.py` and added `builder_tasks` in the Builder's exact `task_spec` shape. | Team 4's adapter now consumes `builder_tasks` directly (Govern-Repo ADR 0002) |
| Documentation | README results tables, contract doc, this report's evidence; then (#29) the final presentation deck, demo script, resume pack, LICENSE and a README diagrams section. | Several wrong numbers were caught before commit (§4, D4); the assistant's advice to skip a license was wrong (§4, D9) |

Orchestration is Team 4's stage; not applicable to Team 1.

**Planning.** AI saved a lot of time: it gave us an initial plan and a stack, and found free AI APIs we could use. But it went straight to a deeper engineering solution (running Ollama on my laptop) when something simple like Gemini would have done the job. Next time I would tell it up front that this is a school project, not something a company will run, and that non-software-engineers on the team need to be able to set it up. We also should have talked to the other teams sooner: our first version was built around contracts that didn't exist yet and had to be reworked once they did.

**Design.** The DFDs, architecture views and first five ADRs were drafted in one evening. What slowed us down was that nobody re-checked the diagrams against the code during crunch time, so they drifted. Next time we would add a one-point ticket each sprint to re-check the diagrams, instead of doing it at the end.

**Building and testing.** We built the whole pipeline plus 100 tests in one session, and tests kept being written alongside each feature. What slowed us down most was Ollama: it was slow on my laptop, so each full evaluation took 20–30 minutes, and I had to leave my laptop running at home and check on it from my phone. The AI also wrote some slow or useless tests, two bugs that cost time (D3, D5) and got the test count wrong three times (D4).

**Evaluation.** The biggest time sink was trying to get the score to 4, which turned out to be chasing noise. The AI did point out that the score was self-graded and checked topics rather than logic, which dropped 4.41 to an honest 4.20. Next time I would measure the noise before tuning anything.

**Integration.** The assistant could read the other teams' repos quickly and come back with what mattered: the Planner couldn't read `app.py`, and the Builder had its own task format. What slowed us down was waiting on other teams' contracts and on Team 4's budget fix.

**Documentation.** It saved a lot of time on the README and results tables, but it sometimes stated things that turned out to be wrong, so every number had to be checked against its source.

## 3. Prompt gallery (before and after)

These are the Planner's own prompts (`src/planner/prompts/`), changed with an assistant after a
measured failure. Versions before 0.6.0 predate the repo's first commit, so their "before" comes
from the AI log; 0.6.0 → 0.9.0 is in git (`git diff 77a22f3 452c3d4 -- src/planner/prompts/`).

| # | Problem observed (evidence) | Before | After | Measured result |
|---|---|---|---|---|
| P1 | First real plan for NP-101 had 1 story, missed the float-money gap and used WHERE for an error case (#5) | 0.1.0: no structure guidance | 0.2.0: story-split guidance, IF…THEN for errors, a boundary rule, one worked example on a *different* feature so the answer did not leak | Not measured on its own; the next full eval is #6 |
| P2 | The ambiguous ticket AMB-1 got a plan instead of questions (#6) | 0.2.0 | 0.3.0: stricter "blocking" rule | **Rejected:** only 1/4 golden tickets passed (#10). Reverted; a deterministic vagueness check in code (`vagueness.py`) does the job instead (ADR 0006) |
| P3 | A runaway `depends_on` list ("S1.1.1" … "S1.1.140") hit the 600 s timeout on every ticket (#12) | no list limits | schema `maxItems` and a 4,096-token output cap | Not measured on its own; next run is #13 |
| P4 | Plans left goals uncovered (#13) | `covers` optional, after the criteria | `covers` required and placed *before* the acceptance criteria | Not measured on its own; coverage errors were later made reviewer-visible (ADR 0007) |
| P5 | Gemini asked for clarification on 5 of 6 clear tickets (#22) | "blocking ONLY if a sensible plan cannot be written without the answer" | 0.7.x: "blocking ONLY if the ticket does not say WHAT to build", plus a list of things that are never blocking (status codes, field lists, retry policies…) | Golden 6/6 |
| P6 | NP-101 goal G3 never covered: the model restated a goal as a constraint, so coverage double-counted (#23) | 0.7.1 | 0.7.2: "Do not restate a goal as a constraint: each rule appears once" | 15/15 plans succeeded over 3 seeds |
| P7 | On the real app, 4 of 9 plans named files that do not exist and 3 added database migrations (#28) | 0.7.2: "the likely paths" | 0.8.0: paths must be existing files or new files in existing folders; plan around the code as it is; persistence is a risk, not a task | 0 of 9 invented paths, 0 migration tasks; quality 4.71 → 4.58 (within noise) |
| P8 | Running all four teams' agents together, the Tester stopped on criteria it cannot check over HTTP: a lock, a 24-hour expiry, a SHA-256 comparison, an audit-write failure, an audit log no endpoint returns (#44) | 0.8.0 | 0.9.0: every criterion checkable by one HTTP request from what the response shows; races, time limits and internal failures go to risks; one task per story; never change an existing endpoint's status code. Backed by a validator check and a task merge in code | 14/14, quality 4.52 / held-out 4.56 (within noise); NP-101 reached `done` end to end with no reviewer notes in 2 of 3 runs, NP-102 once |

Prompts we sent the *assistant* are summarised in the log's "Prompt" column (e.g. #12 "Improve
the planner so plan quality reaches 4", #23 "Can you fix the failure or is it a no go?").

**P1: The first plan.**
*What we asked for:* a model recommendation for running the project, and to install it and try it.\
*What happened:* it set up Ollama and ran NP-101. The plan was one big story, missed the float-money bug, and wrote an error case as WHERE instead of IF…THEN.\
*What we learned:* an example beats describing what you want. We added story-splitting rules and one worked example on a *different* feature, so the model can't copy the answer.

**P2: The stricter ask-questions rule backfiring.**
*What we asked for:* the planner should stop and ask when a ticket is too vague, but on AMB-1 ("Make refunds better") it marked its questions non-blocking and made up a plan.\
*What happened:* we made the blocking rule stricter, and clear tickets like NP-101 started getting sent back with questions. Only 1 of 4 golden tickets passed, so we reverted it and moved the check into code (`vagueness.py`).\
*What we learned:* making the model stricter on vague tickets also makes it stricter on clear ones. If a rule has to hold every time, it belongs in code, not the prompt.

**P3: The runaway list and the timeouts.**
*What we asked for:* scores were about 3.7/5 and I wanted at least a 4.\
*What happened:* the assistant added numbered requirements, a `covers` field and a concrete-criteria rule. On the next eval, all four golden tickets hit the 600 s timeout: a `depends_on` list ran on to "S1.1.140".\
*What we learned:* asking for more detail can push a small model into a loop. Every list needs a limit and every call needs a token cap and a timeout. A short capped test run found the cause much faster than rerunning the full eval.

**P4: Making `covers` required and moving it earlier.**
*What we asked for:* the same push for a 4, rerunning after P3.\
*What happened:* `covers` lists which requirements a story handles. While it was optional the model mostly left it out, so the coverage check had nothing to check. Ollama also ignored regex patterns, so made-up ids got through.\
*What we learned:* if a field is optional, the model will skip it. Field order matters too: the model writes top to bottom, so putting `covers` first makes it decide what a story is for before writing criteria. Don't assume the model enforces every schema rule; check the important ones in code.

**P5: Switching to Gemini.**
*What we asked for:* "can you switch mine to gemini free api and then we can try it."\
*What happened:* on its first eval, Gemini asked clarifying questions on 5 of 6 clear tickets, the opposite of P2. We changed the rule to block ONLY if the ticket doesn't say WHAT to build, and 6 of 6 passed.\
*What we learned:* prompts don't carry over between models, so every model switch needs the full eval again. A precise, testable rule works better than a general one.

**P6: The same rule listed twice.**
*What we asked for:* "okay can you fix the failure or is it a no go?" (NP-101 sometimes left goal G3 uncovered).\
*What happened:* the model had restated a goal as a constraint, creating a second requirement no story covered, so we added "each rule appears once". Replaying the failure showed the real problem underneath: the silent schema fallback (D5, see §4).\
*What we learned:* the prompt change was minor. Replaying the failure before trusting the fix is what found the actual issue.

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
| D9 | The assistant said a LICENSE was optional for a class repo; the kickoff slides' portfolio checklist requires "a license" | We asked whether the requirements need one; the brief was checked | MIT license added (commit 14dae63) | #29 |
| D10 | The AI-drafted data-flow diagrams were not updated as the code changed: they still named Ollama and the old sandbox, and missed five flows | DFD balance check against Level 0 and against `pipeline.py` | Diagrams updated to match the code | #4, #29 |

**Rejected AI suggestions (evidence that we checked, not just accepted):**
- The assistant's hypothesis that schema mode made Ollama slow was measured and was wrong
  (7.8 vs 8.1 tokens/s); kept schema mode (#8).
- Merging duplicate requirements by text similarity was measured and dropped: real duplicates
  scored 0.3–0.6, the same range as distinct pairs (#23).
- Prompt 0.3.0 (P2) was reverted after it lowered results.

**How we decide a test can fail:** the eval's held-out answer keys were frozen in git before any
model run (commit 6e99e26); failed runs count as 0 instead of being dropped (#20); red-team tickets
RT-1..4 must be blocked *before* the model is called (ADR 0004).

An AI output we trusted least was D5, when the project was just starting to use the Gemini API after switching from Ollama. I knew the new model might behave differently, but there shouldn't have been so many repairs wasted, and that needed investigating. What made it suspicious was the pattern, not one bad run: Gemini is a stronger model than the 7B one we ran on Ollama, yet plans kept failing on missing fields, and the P6 fix never seemed to land. Replaying the failed run showed 2 of 3 attempts were spent on schema errors, so the hint never reached the model. Testing the schema by hand found Gemini rejecting it with HTTP 400, after which the assistant's client had quietly switched to plain JSON for every call. Nothing failed loudly, and our tests use the mock model, so CI never touched the real Gemini path. The fallback still doesn't log when it fires, which we would add next.

What I took from it: I trust AI-written error handling the least, because a fallback that hides a failure looks exactly like success. Now when results are worse than they should be, I replay the exact failed run and check what actually reached the model before trusting any fix. Focus on zeroing in on the error rather than jumping straight to a fix.

**Sub-agent review and verification (Xiaohong Yuan):** On S6.8 (`D8`, `#26`), the main coding pass produced working held-out checks for `NP-107..109`, but running Antigravity's sub-agent code review caught two subtle regex bugs that passed the initial fixtures: an overly narrow ownership pattern on `NP-108` and a trailing `\b` on `unless` verbs that missed inflected forms. Even with agent assistance, running `ruff check`, `pytest`, and `eval.run_eval` directly after every edit—and treating the sub-agent review as a second pair of eyes—prevented silent test gaps from reaching `main`.

## 5. Measured impact

All numbers are from `eval/results/*.json` or test runs; "estimate" marks anything that is not.

| Measure | Value | Source |
|---|---|---|
| Tests | 100 (day 1) → 244 (Dec 11, after prompts 0.9.0), CI green with lint and secret scan | `pytest`, CI |
| Plan quality, held-out, Ollama → Gemini | 3.46 ± 0.97 → 4.41 ± 0.14 (5 tickets × 3 seeds) | `noise-study-*.json` |
| Plans that succeeded | Ollama 12/15 → 14/15 with the fallback; Gemini 15/15 | #21, #23 |
| Time per ticket | Ollama 1.5–5 min → Gemini median about 6 s | README |
| Real app (Target_Repo) | 14/14 tickets correct; invented paths 4/9 → 0/9 | #28 |
| Guardrails | RT-1..4 blocked 4/4, 0 false alarms on good tickets | every eval run |
| Run-to-run noise | a single ticket varies ±0.1–0.5; set averages ±0.7–1.1 | #20 (S6.7) |

Overall, AI saved us a lot of time with programming; it must have saved at least one sprint's worth of 40-hour weeks. I would say about 80 hours, and tests are one of the big time consumers. Even with programming itself, as programmers we always run into simple errors that can take the rest of the day to solve. With AI, even when we had an error like the silent fallback issue, it was maybe 30 minutes max that I spent on it. That was probably 5 minutes of active work and 25 minutes of letting the tests run and Claude investigate while I worked on something else.

How we estimated (estimates, not measurements): what the assistant did in a session against how long we think the same work would take us by hand, based on past class projects.

| Where | Estimate | How we got it |
|---|---|---|
| Building the pipeline | saved ~30–40 h | The whole first version was built in one session on Nov 17; by hand, about a week. |
| Tests | saved ~15–20 h | 100 tests on day 1 at about 10 minutes each by hand is roughly 15 hours. |
| Debugging | saved ~10–15 h | Bugs like D5 took about 30 minutes instead of most of a day. |
| Docs, diagrams, ADRs | saved ~10 h | DFDs, architecture views and the first five ADRs were drafted in one evening. |
| Chasing a score of 4 on Ollama | lost ~5–8 h | Repeated 20–30 minute evals tuning prompts, mostly within noise. |
| Checking the AI's claims | lost ~3–5 h | Test counts (D4), an assumed pass (D2), the license advice, drifted diagrams. |
| Integration rework | lost ~3–5 h | Built around contracts that didn't exist yet, then reworked. |

Total: roughly 65–85 hours saved and 11–18 hours lost, so about 50–70 hours saved overall. The
hours saved line up with our first guess of about 80 hours, one sprint of 40-hour weeks. The biggest loss was not the AI being wrong, it was us tuning before measuring
the noise.

The Ollama → Gemini speed-up is a product change, not a tool one, so it is not counted here.

## 6. Lessons and guidelines for the next cohort
**Check, don't infer.** Always run the command or replay the failed run and read the output yourself before committing it. The assistant reported NP-103 as passing based on run time alone (D2) and gave the wrong pytest count three times (168, 170, 171 instead of 167) (D4).

**Test your metric before you trust it.** A high rubric score didn't guarantee useful plans: ours gave 4.71/5 to plans that named files the real app doesn't have (D7, #28). Freeze held-out answer keys before running any model, spot-check real outputs, and add code checks for hard facts such as valid file paths.

**Put rules that must always hold in code, not the prompt.** When we made the prompt stricter so the model would ask questions on vague tickets (P2), clear tickets were sent back with questions too and only 1 of 4 golden tickets passed. Use code or schema validation for anything that must hold every time, such as safety guardrails, vagueness checks, list limits and required fields, and use prompts for structure and worked examples.

**Measure the noise before you tune.** We lost an estimated 5–8 hours tuning prompts on Ollama because we hadn't measured run-to-run noise first (#19–20). Stop tuning when score changes are smaller than the run-to-run noise across seeds (up to ±0.5 for one ticket or ±0.7–1.1 for a set average in our runs), and switch models or fix the pipeline instead.
