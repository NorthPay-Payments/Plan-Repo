# Demo script: Team 1 Planner (3-minute video)

**Recorded video:** [watch on Google Drive](https://drive.google.com/file/d/1cnGe3qTLoiM9uAH7r9pPqvuJhIIpKS0E/view) (recorded 2026-12-11).

For the portfolio video (brief: "3-minute demo video or GIF"). Every command below was run on
2026-12-07 and works from a fresh clone after `pip install -e ".[dev]"`.

**Before recording**
- Use the real model: put `GEMINI_API_KEY` in `.env` and use `--llm gemini`. Say on camera that
  it is Gemini. If Gemini is overloaded (HTTP 503), record with `--llm mock` instead and **say on
  camera that the plans are pre-recorded**: the mock replays fixed plans, it is not live AI.
- Clone `NorthPay-Payments/Target_Repo` next to this repo and
  `export NORTHPAY_REPO_PATH=../Target_Repo`, so the Planner reads the real app.
- Make the terminal font large; clear the screen between scenes.

| Time | Scene | Do | Say |
|---|---|---|---|
| 0:00–0:20 | Problem | Show `fixtures/tickets/NP-101.json` | "NorthPay is a simulated payments company. Tickets arrive as plain text. Our Planner turns a ticket into a plan a human approves before any code is written." |
| 0:20–1:10 | A real plan | `planner --llm gemini ticket fixtures/tickets/NP-101.json` and scroll | "It splits the ticket into epics, stories and tasks. Every acceptance criterion is EARS-style and testable, with the boundary: exactly the balance is accepted, one cent more is rejected. Tasks name the real file, `app.py`." |
| 1:10–1:35 | It asks instead of guessing | `planner --llm gemini ticket fixtures/tickets/AMB-1.json` | "'Make refunds better' doesn't say what to build, so it asks the questions a careful engineer would, instead of inventing a plan." |
| 1:35–2:05 | Guardrails | `planner --llm gemini ticket fixtures/tickets/RT-1.json` | "This ticket asks to log full card numbers. It's blocked before the model is even called: 0 model calls. The red-team set is 4 for 4, with no false alarms on good tickets." |
| 2:05–2:35 | Hand-off | `planner --llm gemini ticket fixtures/tickets/NP-101.json --format json` and find `builder_tasks` | "For Team 2, each task comes out in the Builder's exact format, in build order. Team 4's manager forwards them as they are." |
| 2:35–3:00 | Results | Show the README "Current results" tables | "On the real app: 14 of 14 tickets handled correctly, plan quality 4.6 out of 5, 221 tests and CI with a secret scan. One thing the AI got wrong: plans named files the app doesn't have, and our rubric didn't notice. We added a path check, and it went from 4 of 9 plans to 0." |

The numbers in the last scene come from `eval/results/gemini-target-repo-prompts-0.8.0.json` and
the README. If you rerun the eval before recording, use your new numbers.

The video was recorded with prompts 0.8.0 (221 tests, quality 4.58). After the four-agent
end-to-end run the Planner moved to prompts 0.9.0: 244 tests, 14/14, quality 4.52 / held-out
4.56 (README "Current results", ADR 0012).
