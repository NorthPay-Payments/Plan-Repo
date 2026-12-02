"""Interface contract v0.1 (DRAFT, proposed by Team 1 until Team 4 publishes the registry).

Shapes follow Appendix B of the capstone brief. Every agent accepts a TaskEnvelope and
returns a ResultEnvelope. Unknown fields are rejected so contract drift is caught early.
"""
from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

CONTRACT_VERSION = "0.1"
SUPPORTED_CONTRACT_VERSIONS = {"0.1"}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Status(StrEnum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    NEEDS_CLARIFICATION = "needs_clarification"
    BLOCKED_BY_GUARDRAIL = "blocked_by_guardrail"


class Ticket(Strict):
    ticket_id: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=300)
    description: str = Field(default="", max_length=20_000)
    source: str | None = Field(default=None, description="product | compliance | support | ...")


class RepoRef(Strict):
    """Read-only repository context. `path` is a local checkout; `url` is informational."""

    path: str | None = None
    url: str | None = None
    branch: str = "main"


class PlanInputs(Strict):
    ticket: Ticket
    repo_ref: RepoRef | None = None
    clarifications: list[str] = Field(
        default_factory=list,
        description="Human answers to earlier open questions, appended on a re-run.",
    )


class Constraints(Strict):
    max_iterations: int = Field(default=2, ge=1, le=5, description="Plan repair attempts.")
    read_paths: list[str] = Field(
        default_factory=lambda: ["app.py", "app/", "src/", "tests/", "README.md"],
        description="Repository paths the Planner may read. The Planner never writes.",
    )
    approved_dependencies: list[str] | None = Field(
        default=None, description="Overrides the default dependency allow-list."
    )


class Budget(Strict):
    max_tokens: int = Field(default=60_000, gt=0)
    max_seconds: float = Field(default=300, gt=0)


class TaskEnvelope(Strict):
    contract_version: str
    run_id: str = Field(min_length=1)
    task_id: str = Field(min_length=1)
    agent: Literal["planner"]
    type: Literal["plan_ticket"]
    inputs: PlanInputs
    constraints: Constraints = Field(default_factory=Constraints)
    budget: Budget = Field(default_factory=Budget)


class Artifact(Strict):
    type: str
    uri: str


class Metrics(Strict):
    iterations: int = 0
    tokens: int = 0
    seconds: float = 0.0
    llm_calls: int = 0


class ErrorItem(Strict):
    code: str
    message: str


class ResultEnvelope(Strict):
    contract_version: str = CONTRACT_VERSION
    run_id: str
    task_id: str
    agent: Literal["planner"] = "planner"
    status: Status
    outputs: dict[str, Any] = Field(default_factory=dict)
    artifacts: list[Artifact] = Field(default_factory=list)
    metrics: Metrics = Field(default_factory=Metrics)
    errors: list[ErrorItem] = Field(default_factory=list)
