"""Adapter for the manager's shared format (NorthPay-Payments/Govern-Repo `contract.py`, "1.0").

The manager sends   {contract_version: "1.0", run_id, agent, attempt, inputs: {ticket_id, ...}}
and expects back    {contract_version: "1.0", run_id, agent, status, outputs, errors}.

We translate it to our richer v0.1 TaskEnvelope, run the normal pipeline, and translate the
result back. Nothing is dropped: artifacts and metrics travel inside `outputs`, and each error
becomes a "CODE: message" string.

Where the ticket text comes from (the manager only promises `inputs.ticket_id`), first match:
  1. inputs.ticket        a full ticket object {ticket_id, title, description, source}
  2. inputs.title (+ inputs.description, inputs.source)
  3. a file <ticket_id>.json in PLANNER_TICKETS_DIR (default: fixtures/tickets)
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from planner.contract import CONTRACT_VERSION, ResultEnvelope, Status

MANAGER_CONTRACT_VERSION = "1.0"
_TICKET_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
_DEFAULT_TICKETS_DIR = Path(__file__).resolve().parents[2] / "fixtures" / "tickets"
_REPO_REF_KEYS = {"path", "url", "branch"}


class ManagerTaskError(ValueError):
    """The manager's task can't be turned into a planner envelope."""


def is_manager_task(body: Any) -> bool:
    return isinstance(body, dict) and str(body.get("contract_version")) == MANAGER_CONTRACT_VERSION


def _tickets_dir() -> Path:
    return Path(os.getenv("PLANNER_TICKETS_DIR") or _DEFAULT_TICKETS_DIR)


def _load_ticket(ticket_id: str) -> dict:
    if not _TICKET_ID.match(ticket_id):  # also stops path tricks like ../../etc
        raise ManagerTaskError(f"ticket_id {ticket_id!r} is not a valid ticket id")
    path = _tickets_dir() / f"{ticket_id}.json"
    if not path.is_file():
        raise ManagerTaskError(
            f"no ticket text for {ticket_id}: send inputs.ticket or inputs.title, "
            f"or add {path.name} to the tickets folder")
    try:
        return json.loads(path.read_text())
    except ValueError as e:
        raise ManagerTaskError(f"{path.name} is not valid JSON") from e


def _ticket_from(inputs: dict, ticket_id: str) -> dict:
    if isinstance(inputs.get("ticket"), dict):
        ticket = dict(inputs["ticket"])
        ticket.setdefault("ticket_id", ticket_id)
        if ticket["ticket_id"] != ticket_id:
            raise ManagerTaskError(
                f"inputs.ticket.ticket_id {ticket['ticket_id']!r} != inputs.ticket_id "
                f"{ticket_id!r}")
        return ticket
    if inputs.get("title"):
        return {"ticket_id": ticket_id, "title": inputs["title"],
                "description": inputs.get("description", ""),
                **({"source": inputs["source"]} if inputs.get("source") else {})}
    return _load_ticket(ticket_id)


def from_manager_task(task: dict) -> dict:
    """Manager task (1.0) -> our TaskEnvelope dict (0.1). Raises ManagerTaskError."""
    if task.get("agent") != "planner":
        raise ManagerTaskError(f"agent must be 'planner', got {task.get('agent')!r}")
    run_id = task.get("run_id")
    if not isinstance(run_id, str) or not run_id:
        raise ManagerTaskError("run_id is required")
    attempt = task.get("attempt", 1)
    if not isinstance(attempt, int) or isinstance(attempt, bool) or attempt < 1:
        raise ManagerTaskError(f"attempt must be a positive integer, got {attempt!r}")
    inputs = task.get("inputs")
    if not isinstance(inputs, dict):
        raise ManagerTaskError("inputs must be an object")
    ticket_id = inputs.get("ticket_id")
    if not isinstance(ticket_id, str) or not ticket_id:
        raise ManagerTaskError("inputs.ticket_id is required")

    plan_inputs: dict[str, Any] = {"ticket": _ticket_from(inputs, ticket_id)}
    if isinstance(inputs.get("clarifications"), list):
        plan_inputs["clarifications"] = [str(c) for c in inputs["clarifications"]]
    if isinstance(inputs.get("repo_ref"), dict):
        # Other teams' repo_ref carries extra keys (Builder: base); keep only what we read.
        ref = {k: v for k, v in inputs["repo_ref"].items() if k in _REPO_REF_KEYS}
        if ref:
            plan_inputs["repo_ref"] = ref
    return {
        "contract_version": CONTRACT_VERSION,
        "run_id": run_id,
        "task_id": f"plan-{ticket_id}-a{attempt}",
        "agent": "planner",
        "type": "plan_ticket",
        "inputs": plan_inputs,
    }


def to_manager_result(task: dict, result: ResultEnvelope) -> dict:
    """Our ResultEnvelope -> the manager's result shape (Govern-Repo `make_result`)."""
    outputs = dict(result.outputs)
    outputs["task_id"] = result.task_id
    outputs["artifacts"] = [a.model_dump() for a in result.artifacts]
    outputs["metrics"] = result.metrics.model_dump()
    return {
        "contract_version": MANAGER_CONTRACT_VERSION,
        "run_id": str(task.get("run_id") or result.run_id),
        "agent": "planner",
        "status": str(result.status),
        "outputs": outputs,
        "errors": [f"{e.code}: {e.message}" for e in result.errors],
    }


def manager_failure(task: dict, code: str, message: str) -> dict:
    return {
        "contract_version": MANAGER_CONTRACT_VERSION,
        "run_id": str(task.get("run_id") or "unknown"),
        "agent": "planner",
        "status": str(Status.FAILED),
        "outputs": {},
        "errors": [f"{code}: {message}"],
    }


def run_manager_task(planner, task: dict) -> tuple[dict, bool]:
    """Run a manager task. Returns (result dict, True if the task itself was invalid)."""
    try:
        envelope = from_manager_task(task)
    except ManagerTaskError as e:
        return manager_failure(task, "INVALID_ENVELOPE", str(e)), True
    result = planner.run(envelope)
    invalid = any(e.code in {"INVALID_ENVELOPE", "UNSUPPORTED_CONTRACT_VERSION"}
                  for e in result.errors)
    return to_manager_result(task, result), invalid
