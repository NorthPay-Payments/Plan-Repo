# DFD Level 1: Planner Agent internals

Balances with Level 0: same external entities and the same flows across the boundary
(task envelope in, result envelope out, source file excerpts in, prompts out, JSON drafts in).
Stores: D1 dependency allow-list, D2 prompt templates, D3 LLM record/replay cache,
D4 run artifacts, D5 team conventions. No flow connects a store to an entity or to another store.

```mermaid
flowchart TB
    ORCH["Orchestrator (Team 4)"]
    REPO["NorthPay repository (Target_Repo, or the sandbox)"]
    LLM["LLM runtime (Gemini API; Ollama as offline backup)"]

    P1(["1.0 Validate envelope"])
    P2(["2.0 Screen ticket"])
    P3(["3.0 Analyse ticket"])
    P4(["4.0 Gather repo context"])
    P5(["5.0 Draft plan"])
    P6(["6.0 Validate and repair plan"])
    P7(["7.0 Assemble result"])
    P8(["8.0 Call LLM within budget"])

    D1[("D1 Dependency allow-list")]
    D2[("D2 Prompt templates")]
    D3[("D3 LLM record/replay cache")]
    D4[("D4 Run artifacts")]
    D5[("D5 Team conventions")]

    ORCH -- "task envelope" --> P1
    P1 -- "validated ticket + constraints" --> P2
    P1 -- "envelope errors" --> P7
    D1 -- "approved packages" --> P2
    P2 -- "blocking guardrail findings" --> P7
    P2 -- "redacted ticket + flags" --> P3
    D2 -- "templates" --> P3
    D2 -- "templates" --> P5
    D5 -- "matching convention sections" --> P5
    D5 -- "executable convention checks" --> P6
    D1 -- "approved packages" --> P5
    D2 -- "templates" --> P6
    P3 -- "analysis prompt" --> P8
    P8 -- "analysis JSON" --> P3
    P3 -- "blocking questions (model or vagueness backstop)" --> P7
    P3 -- "ticket analysis" --> P4
    REPO -- "source file excerpts" --> P4
    P4 -- "analysis + code outline + repo excerpts" --> P5
    P4 -- "repo file list" --> P6
    P5 -- "plan prompt" --> P8
    P8 -- "plan JSON" --> P5
    P5 -- "draft plan" --> P6
    P6 -- "repair prompt, then one fresh-seed retry" --> P8
    P8 -- "repaired plan JSON" --> P6
    P6 -- "valid plan + warnings (incl. UNRESOLVED paths/conventions), or failure" --> P7
    P8 -- "prompts" --> LLM
    LLM -- "JSON drafts" --> P8
    P8 -- "recorded replies" --> D3
    D3 -- "cached replies" --> P8
    P8 -- "budget exceeded" --> P7
    P7 -- "plan.json, summary.md" --> D4
    P7 -- "result envelope" --> ORCH
```

| Process | Code |
|---|---|
| 1.0 | `pipeline.Planner.run` (Pydantic `TaskEnvelope`) |
| 2.0 | `guards.check_ticket`, `guards.redact_pans` |
| 3.0 | `_Run._understand` + `prompts/understand.md`; vagueness backstop `vagueness.is_too_vague` (ADR 0006) |
| 4.0 | `repo_search.RepoSearch.context_block` (search hits + code outline), `RepoSearch.files` (file list for the path check) |
| 5.0 | `_Run._plan` (first attempt) + `prompts/plan.md` + `knowledge.retrieve` (D5) |
| 6.0 | `validators.validate_plan`, `check_conventions` (D5), `check_paths` (file list from 4.0), `check_http_testable` (ADR 0012) + `prompts/repair.md`; `merge_tasks_per_story` (one build step per story); `_Run._plan_with_fallback` (one fresh-seed retry, ADR 0010) |
| 7.0 | `_Run._done`, `summary.py`, `handoff.builder_tasks` (tasks in the Builder's `task_spec` shape, build order) |
| 8.0 | `_Run._call` + `llm/` (`RecordReplayLLM`, `GeminiClient`, `OllamaClient`), budget checks |
