"""Command line: run the Planner on a ticket or envelope, export schemas.

  planner ticket fixtures/tickets/NP-101.json        # wraps a ticket in an envelope
  planner run fixtures/envelopes/np-101.json         # runs a full task envelope
  planner run fixtures/envelopes/np-101.manager.json # manager's "1.0" format works too
  planner schemas --out schemas/                     # export JSON Schemas
"""
from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path

from planner.contract import CONTRACT_VERSION, ResultEnvelope, TaskEnvelope
from planner.llm import build_fallback_llm, build_llm
from planner.manager_contract import (
    MANAGER_CONTRACT_VERSION,
    ManagerResult,
    ManagerTask,
    is_manager_task,
    run_manager_task,
)
from planner.pipeline import Planner
from planner.plan_models import Plan, TicketAnalysis


def envelope_for_ticket(ticket: dict, clarifications: list[str] | None = None,
                        run_id: str | None = None, max_seconds: float | None = None,
                        max_iterations: int | None = None) -> dict:
    env = {
        "contract_version": CONTRACT_VERSION,
        "run_id": run_id or f"run-{uuid.uuid4().hex[:8]}",
        "task_id": f"plan-{ticket['ticket_id']}",
        "agent": "planner",
        "type": "plan_ticket",
        "inputs": {"ticket": ticket, "clarifications": clarifications or []},
    }
    if max_seconds:
        env["budget"] = {"max_seconds": max_seconds}
    if max_iterations:
        env["constraints"] = {"max_iterations": max_iterations}
    return env


def export_schemas(out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    written = []
    models = {"task_envelope": (TaskEnvelope, CONTRACT_VERSION),
              "result_envelope": (ResultEnvelope, CONTRACT_VERSION),
              "plan": (Plan, CONTRACT_VERSION),
              "ticket_analysis": (TicketAnalysis, CONTRACT_VERSION),
              "manager_task": (ManagerTask, MANAGER_CONTRACT_VERSION),
              "manager_result": (ManagerResult, MANAGER_CONTRACT_VERSION)}
    for name, (model, version) in models.items():
        path = out / f"{name}.v{version}.schema.json"
        path.write_text(json.dumps(model.model_json_schema(), indent=2) + "\n")
        written.append(path)
    return written


def _print_result(result: ResultEnvelope, fmt: str) -> None:
    if fmt == "json":
        print(result.model_dump_json(indent=2))
    else:
        print(f"status: {result.status}   metrics: {result.metrics.model_dump()}")
        for e in result.errors:
            print(f"error {e.code}: {e.message}")
        print()
        print(result.outputs.get("summary_markdown", ""))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="planner", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--llm", choices=["mock", "ollama", "gemini", "replay"],
                    help="overrides PLANNER_LLM")
    ap.add_argument("--artifacts", default="runs", help="where plan.json/summary.md are written")
    ap.add_argument("--max-seconds", type=float,
                    help="time budget for `ticket` (contract default 300; local 7B models "
                         "on a laptop may need ~900)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("ticket", help="plan a ticket JSON file")
    t.add_argument("path")
    t.add_argument("--clarify", action="append", default=[], help="answer to an open question")
    t.add_argument("--format", choices=["md", "json"], default="md")
    r = sub.add_parser("run", help="run a task envelope JSON file")
    r.add_argument("path")
    r.add_argument("--format", choices=["md", "json"], default="json")
    s = sub.add_parser("schemas", help="export JSON Schemas")
    s.add_argument("--out", default="schemas")
    args = ap.parse_args(argv)

    if args.cmd == "schemas":
        for p in export_schemas(Path(args.out)):
            print(p)
        return 0

    planner = Planner(build_llm(args.llm), artifacts_dir=args.artifacts,
                      fallback_llm=build_fallback_llm(args.llm))
    data = json.loads(Path(args.path).read_text())
    if args.cmd == "run" and is_manager_task(data):  # Govern-Repo's "1.0" format
        out, _ = run_manager_task(planner, data)
        print(json.dumps(out, indent=2))
        return 0 if out["status"] != "failed" else 1
    env = (envelope_for_ticket(data, args.clarify, max_seconds=args.max_seconds)
           if args.cmd == "ticket" else data)
    result = planner.run(env)
    _print_result(result, args.format)
    return 0 if result.status != "failed" else 1


if __name__ == "__main__":
    sys.exit(main())
