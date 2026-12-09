# DFD Level 0: Planner Agent (context)

Legend: rectangles = external entities, rounded box = the process, every arrow is labelled with
the data that flows.

```mermaid
flowchart LR
    ORCH["Orchestrator (Team 4)"]
    REPO["NorthPay repository (Target_Repo, or the sandbox)"]
    LLM["LLM runtime (Gemini API; Ollama as offline backup)"]
    P0(["0.0 Plan ticket<br/>(Planner Agent)"])

    ORCH -- "task envelope (ticket, repo_ref, constraints, budget)" --> P0
    P0 -- "result envelope (plan, builder_tasks, summary, open questions, status, metrics)" --> ORCH
    REPO -- "source file excerpts (read-only)" --> P0
    P0 -- "prompts (fenced ticket data, analysis, repo excerpts)" --> LLM
    LLM -- "JSON drafts (analysis, plan)" --> P0
```

The human reviewer is reached through the Orchestrator's plan-approval gate (gate 1), so the
reviewer is outside the Planner's boundary.
