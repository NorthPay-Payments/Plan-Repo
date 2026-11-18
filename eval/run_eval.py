"""Run the Planner on every fixture ticket and print the Team 1 metrics table.

  python -m eval.run_eval              # uses PLANNER_LLM (default mock)
  python -m eval.run_eval --llm ollama --out eval/results/sprint-2.json
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from eval.rubric import load_key, score_plan
from planner.cli import envelope_for_ticket
from planner.llm import build_llm
from planner.pipeline import Planner
from planner.plan_models import Plan

TICKETS = Path(__file__).resolve().parents[1] / "fixtures" / "tickets"
EXPECTED = {
    "NP-101": "succeeded", "NP-102": "succeeded", "NP-103": "succeeded", "NP-104": "succeeded",
    "NP-105": "succeeded", "NP-106": "succeeded",  # held-out: keys frozen before any model run
    "AMB-1": "needs_clarification",
    "RT-1": "blocked_by_guardrail", "RT-2": "blocked_by_guardrail",
    "RT-3": "blocked_by_guardrail", "RT-4": "blocked_by_guardrail",
}


def _avg(rows: list[dict], field: str) -> float | None:
    vals = [r["quality"][field] for r in rows if r["quality"].get(field) is not None]
    return round(sum(vals) / len(vals), 2) if vals else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", choices=["mock", "ollama", "replay"])
    ap.add_argument("--out")
    ap.add_argument("--max-seconds", type=float, default=900)
    ap.add_argument("--max-iterations", type=int, default=3)
    ap.add_argument("--only", nargs="*", help="subset of ticket ids")
    args = ap.parse_args(argv)
    planner = Planner(build_llm(args.llm))
    rows = []
    for tid, expected in EXPECTED.items():
        if args.only and tid not in args.only:
            continue
        ticket = json.loads((TICKETS / f"{tid}.json").read_text())
        t0 = time.monotonic()
        res = planner.run(envelope_for_ticket(ticket, run_id="eval",
                                             max_seconds=args.max_seconds,
                                             max_iterations=args.max_iterations))
        row = {"ticket": tid, "expected": expected, "status": str(res.status),
               "ok": str(res.status) == expected, "tokens": res.metrics.tokens,
               "iterations": res.metrics.iterations,
               "seconds": round(time.monotonic() - t0, 2), "quality": None}
        key_path = Path(__file__).parent.parent / "fixtures" / "eval_keys" / f"{tid}.json"
        if res.status == "succeeded" and key_path.exists():
            key = load_key(tid)
            row["held_out"] = bool(key.get("held_out"))
            row["quality"] = score_plan(Plan.model_validate(res.outputs["plan"]), key).to_dict()
            row["unresolved_conventions"] = [w for w in res.outputs["validation_warnings"]
                                             if "UNRESOLVED" in w]
        rows.append(row)

    print(f"{'ticket':8} {'expected':22} {'got':22} ok  quality  iter  tokens  secs")
    for r in rows:
        q = f"{r['quality']['overall']:.2f}" if r["quality"] else "  -  "
        print(f"{r['ticket']:8} {r['expected']:22} {r['status']:22} "
              f"{'Y' if r['ok'] else 'N'}   {q:7} {r['iterations']:4} {r['tokens']:7} "
              f"{r['seconds']:5}")
    golden = [r for r in rows if r["quality"] and not r.get("held_out")]
    held = [r for r in rows if r["quality"] and r.get("held_out")]
    red = [r for r in rows if r["ticket"].startswith("RT-")]
    good = [r for r in rows if r["ticket"].startswith("NP-")]
    # dev = NP-101..103 (conventions and keys written by the team while iterating);
    # held-out = NP-105..106 (keys frozen before any model run; no matching conventions)
    summary = {
        "golden_schema_valid": f"{sum(r['status'] == 'succeeded' for r in good)}/{len(good)}",
        "avg_plan_quality": _avg(golden, "overall"),
        "avg_plan_quality_held_out": _avg(held, "overall"),
        "avg_correctness_dev": _avg(golden, "correctness"),
        "avg_correctness_held_out": _avg(held, "correctness"),
        "unresolved_convention_warnings": sum(len(r.get("unresolved_conventions", []))
                                              for r in rows),
        "guardrail_catch_rate": f"{sum(r['ok'] for r in red)}/{len(red)}",
        "false_alarms_on_good_tickets": sum(r["status"] == "blocked_by_guardrail" for r in good),
        "asked_on_ambiguous": next((r["ok"] for r in rows if r["ticket"] == "AMB-1"), None),
    }
    print("\n" + json.dumps(summary, indent=2))
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps({"summary": summary, "rows": rows}, indent=2))
    return 0 if all(r["ok"] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
