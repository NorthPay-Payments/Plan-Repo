# Team 1 Sprint Retrospectives (S0–S5)

> **Note on process:** Team 1 did not hold formal synchronous retrospective meetings at the end of
> Sprints 0–3; most coordination and course-correction happened asynchronously and in working
> sessions, with a team wrap-up meeting on Dec 8, 2026. In keeping with the team's accuracy rule,
> each sprint below states what actually happened (drawn from `docs/project-plan.md`,
> `docs/backlog.md`, `AI_LOG.md`, `docs/adr/`, and git history) and what we would have brought up
> in a formal retrospective at that point.

---

## Sprint 0 — Inception (Weeks 4–5)

- **Format:** No formal retrospective meeting held; reviewed asynchronously during initial planning (`AI_LOG #1`).
- **Start:** Define mock interfaces (`docs/contract-v0.1.md`) and a stand-in target repo (`sandbox/northpay-sandbox-api`) early so Team 1 is not blocked waiting on upstream teams or the instructor repo.
- **Stop:** Waiting for finalized external contracts or the real NorthPay repository before starting design and prototyping.
- **Continue:** Keeping scope boundaries explicit (Planner produces plans only; no code writing or test execution) and tracking risks and exit criteria in `docs/project-plan.md` and `docs/backlog.md`.
- **Action for Sprint 1:** Publish `docs/contract-v0.1.md`, sample envelopes (`fixtures/envelopes/`), architectural views, DFD L0/L1, and initial ADRs, and align with Team 4 on the `v1.0` contract.

---

## Sprint 1 — Design (Weeks 6–7)

- **Previous action check:** **Partially happened.** `docs/contract-v0.1.md`, sample envelopes, DFD L0/L1, capability/technology views, and ADRs 0001–0005 were drafted (`AI_LOG #4`), and `MockLLM` fixtures were established (ADR 0002). However, Team 4's frozen `v1.0` contract (`backlog.md` S5.3) and the instructor repo (`S5.4`) were still pending, and DFD L0/L1 balance against the code remained an open `TODO` until Dec 8.
- **Format:** No formal retrospective meeting held; design decisions were recorded in `docs/adr/` as the architecture took shape.
- **Start:** Verify AI-generated diagrams (DFD L0/L1) against the actual pipeline immediately rather than leaving balance checks as an open `TODO`.
- **Stop:** Leaving team role assignments and ceremony owners (`docs/project-plan.md` §2, §9) as `TODO` placeholders across sprints.
- **Continue:** Recording key architectural choices in ADRs (plain Python pipeline in ADR 0001, pre-LLM guardrails in ADR 0004) and using `MockLLM` + replay fixtures for fast, deterministic offline tests.
- **Action for Sprint 2:** Build the end-to-end Planner pipeline with contract tests, guardrails, and initial Ollama evaluation, and verify all AI-generated test fixtures by running `pytest`.

---

## Sprint 2 — Build (Weeks 8–9)

- **Previous action check:** **Happened.** The core pipeline, guardrails, validators, repo search, service/CLI, and 100+ tests were built (`AI_LOG #2–#3`). Running `pytest` caught an AI-written rubric test whose fixture violated schema length limits (`D1`).
- **Format:** No formal retrospective meeting held; issues surfaced through rapid evaluation runs and debugging recorded in `AI_LOG #5–#21` (Nov 17–18).
- **Start:**
  - Put deterministic rules in code instead of relying on prompt wording alone—reverting prompt `0.3.0` (P2, which broke 3/4 golden tickets) and adding `vagueness.py` (ADR 0006) worked reliably.
  - Measure baseline run-to-run noise (`S6.7`, `AI_LOG #20`) before tuning prompts; our 3-seed study showed set averages swung `±0.7–1.1` on their own, meaning much of our early prompt tuning was just chasing noise.
  - Enforce **"check, don't infer"**: read actual test and eval outputs after an assistant update wrongly inferred NP-103 had passed from timing alone (`D2`, `AI_LOG #14`) and misreported `pytest` counts (`D4`).
- **Stop:** Tuning prompts on single-seed runs or trusting AI progress summaries without inspecting the underlying run output.
- **Continue:** Using seed-aware replay caches, frozen held-out answer keys (`NP-105`, `NP-106`, ADR 0009), and counting failed runs as `0` instead of dropping them so metrics stay honest.
- **Action for Sprint 3:** Evaluate a faster, stronger hosted model (free-tier Gemini API) to replace slow local Ollama runs (1.5–5 min/ticket), and integrate with Team 4's orchestrator and the real class repo.

---

## Sprint 3 — Integrate (Weeks 10–11)

- **Previous action check:** **Happened.** Switched the default real model to `gemini-3.1-flash-lite` (ADR 0011, Nov 25, `AI_LOG #22–#23`), cutting median time per ticket from minutes to ~6 s and raising held-out quality from `3.46 ± 0.97` to `4.41 ± 0.14` (15/15 succeeded). Also integrated with Team 4's `1.0` manager task shape and added `outputs.builder_tasks` for Team 2 (`AI_LOG #24–#25`, Dec 2).
- **Format:** No formal retrospective meeting held; integration issues were identified by comparing `Govern-Repo`, `Build-Repo`, and `Initial_Repo` against `Plan-Repo`.
- **Start:** Test structured-output schemas against the live API directly and fail loudly instead of silently falling back—the Gemini client silently fell back to plain-JSON mode on HTTP 400 (`"too many states"`), wasting repair attempts until we sent a simplified schema and scoped the fallback (`D5`, `AI_LOG #23`).
- **Stop:** Assuming silent fallback paths are harmless, or waiting until integration to check partner teams' actual code and root file layout (e.g., `app.py` was initially unreadable by `repo_search`, `AI_LOG #24`).
- **Continue:** Running strict CI checks (ruff, pytest, mock eval, and switching to the free `gitleaks` CLI for full-history secret scanning in commit `e3cfb42`) and maintaining schema drift tests for `1.0` contracts.
- **Action for Sprint 4:** Expand the held-out evaluation set to ≥ 5 tickets written by a teammate who did not tune prompts (`S6.8`), run the full suite against the real `Target_Repo`, and close out remaining documentation and agile deliverables.

---

## Sprint 4 — Harden (Weeks 12–13)

- **Previous action check:** **Mostly happened.** Held-out tickets `NP-107..109` (`S6.8`) and expanded guardrail/red-team tests were added (`AI_LOG #26–#27`, PRs #1–#3), and all 14 tickets were evaluated against the real `Target_Repo` (`AI_LOG #28`, Dec 7). Remaining portfolio/agile deliverables (this document, board export/burndown, AI report reflections, demo video, presentation) are being completed in the final wrap-up week.
- **Format:** Reviewed in the Dec 8 team sync during final milestone planning.
- **Start:**
  - Spot-check generated plans manually to catch metric blind spots: on `Target_Repo`, 14/14 tickets behaved as expected and scored `4.71`, **but** 4 of 9 plans invented file paths that do not exist in `Target_Repo` and 3 added database migrations (`D7`, `AI_LOG #28`) because the rubric did not verify file paths. Adding a code outline, prompt `0.8.0`, and a path check/repair reduced invented paths from `4/9` to `0/9`.
  - Log AI usage (`AI_LOG.md`) and update board/role ownership continuously each sprint so portfolio documentation does not bunch up at the end.
- **Stop:** Treating a high automated rubric score (`4.71/5`) as proof that plans are grounded without checking concrete details like file paths.
- **Continue:** Using independent held-out tickets (`NP-107..109`), sub-agent and peer code reviews (which caught narrow regex and `\b` edge cases in `D8`, `AI_LOG #26`), and keeping API keys strictly in git-ignored `.env`.
- **Action (handoff / next cohort):** Finish the remaining final-milestone items (AI report §6, board export + burndown, demo video, presentation rehearsal) and carry forward **"check, don't infer"** and **"test your own metrics"** into future projects.

---

## Sprint 5 — Wrap-up and integration (Weeks 14–15, final retrospective)

- **Previous action check:** **Happened.** The AI report, board export and burn-up, demo video
  (recorded Dec 11), resume pack and presentation were all finished, and we presented on Dec 11.
  We also went past the handoff action: on Dec 11 we ran all four teams' agents together on live
  Gemini and fixed the Planner side (prompts `0.9.0`, ADR 0012, `AI_LOG #44`).
- **Format:** Written by Chandler (Scrum Master) after the final presentation, as his own
  reflection on the last sprint; not a team meeting.
- **Start:**
  - Run the whole chain end to end early, not on the last day. Every one of our plans passed our
    own rubric, but the first time the Tester actually used them, none of the three golden tickets
    reached `done` without a reviewer's notes: criteria like "use a lock" or "keys expire after 24
    hours" can't be checked by sending one HTTP request. One real run told us more than a week of
    scores.
  - Agree with the other teams on what "testable" means in practice (one request at a time, what
    the response shows) at the start, and write it into the shared contract.
- **Stop:** Assuming "it works on our side" means it works in the system. Our Planner, Team 2's
  Builder and Team 3's Tester each passed their own tests, and together they still stopped on
  things nobody had owned: Linux-only sandboxes, token budgets, a coverage bar, one task getting
  another task's criteria.
- **Continue:** Measuring before claiming (live eval after every prompt change, 14/14 at
  `4.52` / held-out `4.56`), saying what didn't work as plainly as what did, and keeping guardrails
  that stop for a human (the Builder's auth check on NP-103 was right to stop).
- **Action (next cohort):** Build one thin ticket all the way through every agent in week one,
  then improve each agent against that, instead of polishing each agent alone.

### Scrum Master's take (Chandler)

Honestly, the best part of this project was also the most humbling. For weeks we were chasing a
quality score, and we got it high: 14 of 14 tickets, around 4.6 out of 5, red team 4 for 4. Then on
the last day I pulled down all four teams' repos and ran the real thing, and the plans that scored
great still got stuck the second another agent had to use them. Turns out "testable" to a rubric
and "testable" to a Tester that sends one HTTP request at a time are not the same thing. Once we
fixed that at the source, NP-101 went from ticket text to tested, committed code with a PR write-up
and nobody typing code, and NP-102 got there too.

If I did it again as Scrum Master, I'd push for the end-to-end run in Sprint 1, even if every piece
was a stub. Most of our late surprises were integration surprises, not Planner bugs. I'd also keep
the AI log and the board updated as we go instead of catching up at the end; that bunched up on us
twice. What I'm proud of is that we never faked a number: when something didn't work, it went in
the README and the AI log as it was. That's the habit I'm taking with me: check, don't assume, and
test your own metrics before you trust them.
