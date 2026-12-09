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
| Claude Code (Claude Opus 5.5) | agent mode in the desktop app | Chandler Nauta | planning, building, tests, debugging, eval design, integration, docs | personal plan | #1–25, #28–29 |
| Antigravity | agent mode, with a sub-agent code review | Xiaohong Yuan, Dennis Grigoryev, Michelle Ng | coding; held-out eval set (S6.8), guardrail tests, live eval | free | #26, #27 |
| Ollama qwen2.5:7b | local runtime model (product) | Planner | real plans Nov 17–19 | free, local (Apple M4) | #5–21 |
| Gemini gemini-3.1-flash-lite | free API (product) | Planner | real plans from Nov 25 | free tier | #22–23, #27–28 |

**Setup notes (facts):** the Gemini key lives only in a git-ignored `.env`; CI runs the gitleaks CLI on the
full history on every push (22 commits as of Dec 8, no leaks found).

**✍ Team to write:** Dennis Grigoryev and Michelle Ng have no `AI_LOG.md` entries yet; each adds
their own Antigravity sessions so the log matches the "Used by" column above. Larger Gemini models were tried first: the 2.5 models are closed to new keys and the larger flash models returned 503 (AI_LOG #22).

**✍ Team to write:** 
We chose to use Gemini because it was a reliable tool that was easy to set up for everyone in the groups. The Gemini API was also free. Chandler originally tried using Ollama before we made the decisions with the groups and found that Gemini produced better results and passed the tests and scored higher than Ollama. With Gemini it was a far simpler setup compared to Ollama. Ollama also took longer than Gemini. Chandler used Claude Code, while the rest of the team used Antigravity for coding. 
why these tools; what each teammate used; anything you tried and dropped.

## 2. Workflow by stage (one worked example each)

| Stage | Worked example (evidence) | Outcome |
|---|---|---|
| Planning | #1: asked the assistant to read the brief and propose a stack and plan. It proposed Python, Pydantic, FastAPI, a plain pipeline and Ollama + a mock LLM, plus clarifying questions. With this stage it was before we had a meeting with all the groups and served as a trial to see what stack I would recommend for the other groups. Each choice was checked against brief §4, §5 and Appendices B/C. | Modified: we chose a stand-in repo and drafted contract v0.1 because neither existed yet. It led to the first version of the agent, which we did later change the AI API to Gemini because it performed better. |
| Design | #4: the assistant drafted DFD L0/L1, the capability/technology views and the first 5 ADRs in Mermaid. Today there are 11 ADRs. | Checked Dec 8 (#29): Level 1 balances with Level 0, but five flows added to the code after #4 were missing (path check, convention checks, `builder_tasks`, vagueness backstop, fresh-seed retry). They are now drawn, and the labels name Gemini and Target_Repo. |
| Building | #2: the pipeline, guardrails, validators, repo search, LLM layer, service and CLI in one session; 100 tests and 97 % coverage at the end of day 1. | Accepted without hand edits. The scope was set first (a stand-in repo and draft contract, since neither existed). It had only run on a mock model; the first real Ollama runs exposed weak plans and led to the changes in #5–#14 |
| Testing | #3: the assistant's own first rubric test was wrong (its fixture broke a schema length limit); the test run caught it. #26: a sub-agent review caught a too-narrow regex. | Tests grew 100 → 216 (README) |
| Evaluation | #17: the assistant pointed out the rubric checked topics, not logic, and that our score was self-graded; we added correctness checks and froze held-out answer keys before any model run. | Run 7 re-scored 4.41 → 4.20: the honest number was lower |
| Integration | #24–25: compared the other teams' repos with ours; found the Planner could not read the real app's `app.py` and added `builder_tasks` in the Builder's exact `task_spec` shape. | Team 4's adapter now consumes `builder_tasks` directly (Govern-Repo ADR 0002) |
| Documentation | README results tables, contract doc, this report's evidence; then (#29) the final presentation deck, demo script, resume pack, LICENSE and a README diagrams section. | Several wrong numbers were caught before commit (§4, D4); the assistant's advice to skip a license was wrong (§4, D9) |

Orchestration is Team 4's stage; not applicable to Team 1.

**✍ Team to write:** for each stage, what working with the AI was actually like: where it saved
time, where it slowed you down, what you would do differently.
** Our Answer
Document Saved alot of time in making testst for the project, in the planning stage it helped us create a initial plan we can do, and a stack we can use for it. It helped find free AI API's we can use for this project tho i did find it went straight into like deeper level programming skills and all that when a simple solution like gemini would do the job. If i were to do another group project i would previse that I need a solution that non software engineering people can use, and is simple to set up as opposed to having Ollama running from my computer. Also saying that it is a school project and that its not going to be used a company would also help with the simplicity. For this project as well having developed communicaiton with the other teams sooner would have also helped in the overall time spent on planning and all this because at the time it was build around things that didn't exist yet so it had to be reworked later once the other teams created their things. For the Design what saved time was the data-flow diagrams, the architecture views and the first five ADRs were drafted in the same evening. What slowed down was that since it created before other teams code, as we got to crunch time the diagrams were never updated/re-checked to see if it was still up to date so it drifted off what the code represented. Something We should do differently is have a ticket with a single story point to jsut re check the diagram against the sprint rather than at the end.  Build wise what saved us time was we built the whole pipeline plus 100 tests in one session. What slowed us significantly was using OLlama. Ollamma worked slow on my laptop so the full evlauations would take 20-30 mintues each. I would have to leave my laptop open at home and have remote cocntrol enabled on my phone and check on it every so often. There was also two AI-written bugs that cost me some time the fresh-seed fallback crash (D3). There was also the silent Gemini schema fallback (D5). D5 wated repair rounds for a while before it was noticed. Testing wise it saved the most time in that it created all the tests alongside each feature. It did write some slow tests and some that were no good and it would misreported the test count three times (D4). Now for evaluation what slowed us down was trying to have it imporve itself so it can reach a score of 4, this whole rabbithole we went through to get it to perform better which turned out to be measuring noise. The AI did help point that it was self graded and checked topics not logic. which led a grade of 4.41 become a 4.2. Next time i have to measure the noise before tuning anything. For integration what saved time was the asistatn was able to look at the other teams repos quikcly and come back with the necessary info or inisigthts it found. It found that the planner can't read app.py and that the builder had its own task format, and it fixed the CI secret scan that failed becuase of a licencse requirement. What slowed down was waiting for the contracts from other teams, and currently watiing on the budget issue to resolve that team 4 has created. Documentaton it saved alot of tiem with the README, results table. What slowed down was it would hallucinate about certain information that we would later discover was wrong. 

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

**✍ Team to write:** pick at least 6 (from the table or your own sessions) and explain what you learned about prompting from each, especially P2, which made things worse.

**P1: The first plan.**
*What we asked for:* It was the first time I asked for a model recommendation to run the project on, and to install it and try it.\
*What happened:* It recommended Ollama, downloaded it and ran the first NP-101 plan. The plan came back as one big story. It also missed that money was stored as floats, which is a bug, and it wrote an error case in the wrong EARS form: WHERE instead of IF…THEN.\
*What we learned:* The importance of detailed prompting, and of giving an example format and rules. An example beats describing what you want. We added guidance on splitting stories, and the example is on a different feature so the model can't just copy the answer.

**P2: The stricter ask-questions rule backfiring.**
*What we asked for:* The planner is supposed to stop and ask questions when a ticket is too vague. When we ran the planner on the vague ticket AMB-1 ("Make refunds better"), it didn't.\
*What happened:* The model asked the right questions but marked all of them as non-blocking with "assuming the issues are known", then made up a plan anyway. We made a stricter rule about when a question blocks a plan, and it backfired: clear tickets like NP-101 started getting sent back with questions, and only 1 of 4 golden tickets passed. We reverted the prompt and put the check in code instead (`vagueness.py`).\
*What we learned:* More complexity isn't always the answer, asking Claude to help with the prompt is useful, and having everything laid out is important. Making the model stricter on vague tickets also makes it stricter on clear ones. If a rule has to hold every time, it belongs in code, not the prompt.

**P3: The runaway list and the timeouts.**
*What we asked for:* Scores at the time were about 3.7/5 and I wanted to get to at least a 4/5.\
*What happened:* The assistant added numbered requirements, a `covers` field on each story naming which requirements it handles, and a rule that acceptance criteria be concrete. The issue was that on the next full evaluation, all four golden tickets hit the 600 s timeout.\
*What we learned:* A shorter test run showed the cause: a `depends_on` list that never stopped ("S1.1.1" … "S1.1.140") had the model in a loop. The fix was `maxItems` on the lists in the schema and a 4,096-token cap on the reply. I learned that asking for more detail can push a small model into a loop. Every list needs a limit, and every call needs a token cap and a timeout.

**P4: Making `covers` required and moving it earlier.**
*What we asked for:* We were still pushing for a 4, so this was the same goal, rerunning after P3.\
*What happened:* `covers` is a field on each user story in the plan that lists which ticket requirements that story handles. Ollama enforced `maxItems` but ignored regex patterns, so made-up story ids still got through. Since `covers` was optional, the model mostly left it out, so the coverage check had nothing to check. We made `covers` required and put it before the acceptance criteria.\
*What we learned:* If a field is optional, the model will skip it. Field order matters too: the model writes top to bottom, so the fields that decide what an item is for should come first. With `covers` first, the model decides what the story is for before writing its criteria. I also learned not to assume the model enforces every schema rule; check the important ones in code.

**P5: Switching to Gemini.**
*What we asked for:* "can you switch mine to gemini free api and then we can try it."\
*What happened:* The Gemini client was built and the default became `gemini-3.1-flash-lite`. On the first evaluation it asked clarifying questions on 5 of 6 clear tickets, the opposite of the problem we had with Ollama in P2. The fix was changing the blocking rule so a question blocks the plan ONLY if the ticket doesn't say WHAT to build. After that, 6/6 golden tickets passed.\
*What we learned:* Prompts don't carry over between models. The wording that was right for one model made another over-ask, so every model switch needs the full eval run again. A precise, testable rule worked better than a general one.

**P6: The same rule listed twice.**
*What we asked for:* After P5, NP-101 still failed sometimes with goal G3 not covered by any story. We asked "okay can you fix the failure or is it a no go?"\
*What happened:* The first fix was a repair step that tells the model which story probably covers G3, and a new prompt rule: don't repeat a goal as a constraint, because writing it twice created a second requirement that no story covered. Replaying the failure showed the repair hint never reached the model, since 2 of 3 attempts were spent on schema errors. Testing the schema directly found that Gemini had been returning 400 "too many states", and the client had quietly switched to plain JSON mode for every call. That is the silent schema fallback (D5). We fixed it by sending Gemini a simpler schema and only turning off schema mode for the schema it rejects. After that, 15/15 plans succeeded, usually on the first try.\
*What we learned:* The prompt change was minor. Replaying the failure before trusting the fix is what found the actual issue. A quiet fallback is dangerous: everything looked fine while the main safety net was off.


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

An AI output we trusted least was D5, when the project was just starting to use the Gemini API after switching from Ollama. There were failures, and I knew the new model might behave differently, but there shouldn't have been so many repairs wasted on these things, and it needed further investigation. This is the one I was most suspicious about, and the one I found while working with the coding agent. What made it suspicious was the pattern, not one bad run. Gemini is a stronger model than the 7B one we ran on Ollama, but plans were still failing validation on missing fields and burning repair rounds. The fix we were working on at the time (P6, a repair hint for NP-101's uncovered goal G3) never seemed to land. When we replayed the failed run, 2 of the 3 attempts had been spent on schema errors, so the hint never even reached the model. Testing the schema against the Gemini API by hand showed the real problem: Gemini was rejecting our schema with HTTP 400 "too many states", and the client the assistant wrote quietly switched to plain JSON mode for every call after that. Nothing failed loudly, and our tests use the mock model, so nothing in CI ever touched the real Gemini path. The fix was to send Gemini a simpler version of the schema (Pydantic still checks the full limits in our code) and to only drop schema mode for the one schema Gemini rejects, not the whole client. After that, 15 of 15 plans succeeded, usually on the first attempt. The fallback still doesn't log when it fires, which is something we would add next. What I took from it: I trust AI-written error handling the least, because a fallback that hides a failure looks exactly like success. Now when results are worse than they should be, I replay the exact failed run and check what actually reached the model before trusting any fix, instead of tuning prompts on top of a broken layer. Focus on zeroing in on the error rather than jumping straight to a fix.

## 5. Measured impact

All numbers are from `eval/results/*.json` or test runs; "estimate" marks anything that is not.

| Measure | Value | Source |
|---|---|---|
| Tests | 100 (day 1) → 216 (rerun Dec 8), CI green with lint and secret scan | `pytest`, CI |
| Plan quality, held-out, Ollama → Gemini | 3.46 ± 0.97 → 4.41 ± 0.14 (5 tickets × 3 seeds) | `noise-study-*.json` |
| Plans that succeeded | Ollama 12/15 → 14/15 with the fallback; Gemini 15/15 | #21, #23 |
| Time per ticket | Ollama 1.5–5 min → Gemini median about 6 s | README |
| Real app (Target_Repo) | 14/14 tickets correct; invented paths 4/9 → 0/9 | #28 |
| Guardrails | RT-1..4 blocked 4/4, 0 false alarms on good tickets | every eval run |
| Run-to-run noise | a single ticket varies ±0.1–0.5; set averages ±0.7–1.1 | #20 (S6.7) |

Overall, AI saved us a lot of time with programming; it must have saved at least one sprint's worth of 40-hour weeks. I would say about 80 hours, and tests are one of the big time consumers. Even with programming itself, as programmers we always run into simple errors that can take the rest of the day to solve. With AI, even when we had an error like the silent fallback issue, it was maybe 30 minutes max that I spent on it. That was probably 5 minutes of active work and 25 minutes of letting the tests run and Claude investigate while I worked on something else.

How we estimated: we compared what the assistant did in a session with how long we think the
same work would take us by hand, based on past class projects. These are estimates, not
measurements.

| Where | Estimate | How we got it |
|---|---|---|
| Building the pipeline | saved ~30–40 h | The whole first version (contract, guards, validators, repo search, LLM layer, pipeline, CLI) was built in one session on Nov 17. By hand we think that is about a week of work. |
| Tests | saved ~15–20 h | 100 tests on day 1, 216 by Dec 7. At about 10 minutes per test by hand, the first 100 alone is roughly 15 hours. |
| Debugging | saved ~10–15 h | Bugs like the silent Gemini fallback (D5) took about 30 minutes, mostly waiting on runs while the assistant investigated. Bugs like that would normally take us most of a day each. |
| Docs, diagrams, ADRs | saved ~10 h | DFDs, architecture views and the first five ADRs were drafted in one evening. |
| Chasing a score of 4 on Ollama | lost ~5–8 h | Repeated 20–30 minute eval runs tuning prompts, before the noise study showed most of the changes were within run-to-run noise. |
| Checking the AI's claims | lost ~3–5 h | Re-checking things it stated without checking: test counts (D4), a pass it assumed (D2), the license advice, and diagrams that drifted from the code. |
| Integration rework | lost ~3–5 h | The first version was built around contracts that didn't exist yet and had to be reworked once the other teams published theirs. |

Total: roughly 65–85 hours saved and 11–18 hours lost, so about 50–70 hours saved overall. The
hours saved line up with our first guess of about 80 hours, one sprint of 40-hour weeks. The biggest loss was not the AI being wrong, it was us tuning before measuring
the noise.

Note: the speed-up from Ollama (1.5–5 min per ticket) to Gemini (about 6 s) is about the product,
not the tools we built it with, so it is not counted here.

## 6. Lessons and guidelines for the next cohort

**✍ Team to write.** Questions the evidence above raises, to help you start:
- D2 and D4: the assistant stated results it had not checked. What rule did you adopt?
- D7: a high rubric score hid a real problem. How should next year's teams test their own metrics?
- P2 and the vagueness check: when should a rule live in code instead of a prompt?
- #19–20: prompt tuning was mostly measuring noise. When should a team stop tuning?
