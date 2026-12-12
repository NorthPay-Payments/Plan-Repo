# Resume pack: Team 1 Planner

Following the brief's formula: **action + what + how + measured result**. Claim only numbers
you can reproduce; each one below names where it comes from. Describe NorthPay as "a simulated
payments company" and say what *you* owned and the team size (5).

## Team line (anyone on Team 1)

> Built a Planner agent (Python, Pydantic, FastAPI, Gemini API) for a 4-team multi-agent SDLC
> system that turns feature tickets for a simulated payments company into validated epics,
> stories and tasks with testable EARS acceptance criteria; 14 of 14 evaluation tickets handled
> correctly on the target codebase, average plan quality 4.6/5, and 4 of 4 red-team tickets
> blocked with no false alarms.

Sources: `eval/results/gemini-target-repo-prompts-0.9.0.json` (14/14, quality 4.52; held-out
4.56), every eval run (red team 4/4, 0 false alarms).

## Optional second bullets (pick what you personally did)

- **Evaluation:** "Designed an evaluation harness with frozen held-out answer keys and a
  run-to-run noise study (5 tickets × 3 seeds), which showed single-run differences under about
  0.5 were noise." (S6.7, README noise study)
- **Model choice:** "Moved the agent from a local 7B model to the Gemini free API after a measured
  comparison: held-out plan quality 3.46 ± 0.97 → 4.41 ± 0.14, time per ticket minutes →
  about 6 s." (ADR 0011)
- **Guardrails:** "Blocked unsafe tickets (card-number logging, auth bypass, unknown packages,
  prompt injection) in code before any model call." (ADR 0004)
- **Integration:** "Defined the Planner's interface contract and JSON Schemas; the orchestration
  team consumed its output without changes to our code." (`docs/contract-v0.1.md`, Govern-Repo
  ADR 0002)
- **Held-out set:** "Wrote held-out tickets and answer keys (NP-107..109) frozen before any model
  run." (Xiaohong Yuan, AI_LOG #26)

## Be ready to explain in an interview

- Any diagram in `docs/diagrams/` and why the pipeline is plain Python (ADR 0001).
- One thing the AI got wrong: plans named files the real app does not have and the rubric
  scored them well anyway; a path check fixed it (AI report D7).
- Why a high score is not proof: run-to-run noise (S6.7).

## Who owned what

| Person | Owned |
|---|---|
| Chandler Nauta | Scrum Master + Tech Lead. Focused on the AI side of the Planner: wrote and versioned the prompts (up to prompts 0.9.0), moved the agent from a local Ollama model to the Gemini API, and ran the evaluation loop that raised and checked plan quality (14 of 14 tickets, 4.58/5 on Target_Repo), including the path check that cut invented file paths from 4 of 9 plans to 0. Ran all four teams' agents together end to end and fixed the Planner side so tickets reach `done` with no human edits |
| Dennis Grigoryev | Product Owner, Collaboration and communication with other teams, and edited/wrote with AI the presentation and demo scripts. |
| Michelle Ng | Set up the GitHub Project board (vision, epics, stories), exported it, and wrote the sprint velocity notes in docs/board/ |
| Xiaohong Yuan | Held-out tickets NP-107..109 (S6.8), guardrail test coverage, Gemini held-out eval |
| Muaz Fnu| AI Practice Lead |