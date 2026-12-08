# Planner Agent: capability view and technology view

| # | Capability (what) | Technology (how) | Code |
|---|---|---|---|
| C1 | Contract endpoint: accept task envelope, return result envelope | FastAPI `POST /tasks`, Pydantic v2 models, JSON Schema export | `service.py`, `contract.py` |
| C2 | Input guardrails: injection, sensitive data, security bypass, unknown deps, PAN redaction | Python regex rules + Luhn check, allow-list file | `guards.py`, `config/approved_dependencies.txt` |
| C3 | Ticket understanding and ambiguity detection | LLM + `understand` prompt, `TicketAnalysis` schema | `pipeline.py`, `prompts/` |
| C4 | Read-only repository search | Python `pathlib` search limited to `read_paths`, no write API | `repo_search.py` |
| C5 | Story decomposition with EARS criteria and estimates | LLM + `plan` prompt, `Plan` schema | `pipeline.py`, `plan_models.py` |
| C6 | Plan validation (INVEST/EARS/structure) and repair loop | Rule-based validator, capped repair prompt | `validators.py` |
| C7 | Risk and dependency identification | Fields in the `Plan` schema, prompted | `plan_models.py` |
| C8 | LLM access with cost control | Gemini API (default, ADR 0011), Ollama HTTP API (offline backup), MockLLM, record/replay cache, token/time budgets | `llm/` |
| C9 | Human-readable output for gate 1 | Markdown renderer | `summary.py` |
| C10 | Quality evaluation | Rubric scorer + harness over golden/red-team tickets | `eval/` |
| C12 | Domain conventions (long-term project knowledge) | Markdown rules file + keyword retrieval | `knowledge/` |
| C11 | Engineering quality | pytest, pytest-cov, ruff, GitHub Actions CI | `tests/`, `.github/workflows/` |

```mermaid
flowchart LR
    subgraph CAP["Capability view"]
        C1[C1 Contract endpoint] --> C2[C2 Input guardrails] --> C3[C3 Ticket understanding]
        C3 --> C4[C4 Repo search] --> C5[C5 Decomposition + estimates]
        C5 --> C6[C6 Validation + repair] --> C9[C9 Gate-1 summary]
        C7[C7 Risks + dependencies] --- C5
        C8[C8 LLM access] --- C3
        C8 --- C5
        C10[C10 Evaluation] -.-> C1
    end
    subgraph TECH["Technology view"]
        T1[FastAPI + Pydantic v2] --- T2[Regex rules + Luhn + allow-list]
        T3["Gemini 3.1 flash-lite API, Ollama qwen2.5:7b backup"] --- T4[MockLLM + record/replay]
        T5[pathlib read-only search] --- T6[Rule validator]
        T7[pytest + ruff + GitHub Actions]
    end
    C1 -.- T1
    C2 -.- T2
    C8 -.- T3
    C8 -.- T4
    C4 -.- T5
    C6 -.- T6
    C10 -.- T7
```

Swap impact: changing the LLM provider touches only `llm/`. Changing the transport (for example to
MCP or A2A) touches only `service.py`. Team 4's contract v1.0 touches `contract.py` and `schemas/`.
