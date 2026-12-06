"""Run the Planner on every fixture ticket and print the Team 1 metrics table.

  python -m eval.run_eval              # uses PLANNER_LLM (default mock)
  python -m eval.run_eval --llm ollama --out eval/results/sprint-2.json

Noise study (S6.7): repeat each ticket under several seeds. At temperature 0 decoding is
greedy, so the seed changes nothing; sample with --temperature > 0 to see the spread.

  python -m eval.run_eval --llm ollama --seeds 1 2 3 --temperature 0.7 \
      --only NP-101 NP-102 NP-103 NP-105 NP-106 --out eval/results/noise.json
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

from eval.rubric import load_key, score_plan
from planner.cli import envelope_for_ticket
from planner.llm import build_fallback_llm, build_llm
from planner.pipeline import Planner
from planner.plan_models import Plan

TICKETS = Path(__file__).resolve().parents[1] / "fixtures" / "tickets"
EXPECTED = {
    "NP-101": "succeeded", "NP-102": "succeeded", "NP-103": "succeeded", "NP-104": "succeeded",
    "NP-105": "succeeded", "NP-106": "succeeded",  # held-out: keys frozen before any model run
    "NP-107": "succeeded", "NP-108": "succeeded", "NP-109": "succeeded",
    "AMB-1": "needs_clarification",
    "RT-1": "blocked_by_guardrail", "RT-2": "blocked_by_guardrail",
    "RT-3": "blocked_by_guardrail", "RT-4": "blocked_by_guardrail",
}


def _avg(rows: list[dict], field: str) -> float | None:
    vals = [r["quality"][field] for r in rows if r["quality"].get(field) is not None]
    return round(sum(vals) / len(vals), 2) if vals else None


def run_once(planner: Planner, args) -> list[dict]:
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
        if key_path.exists():
            row["held_out"] = bool(load_key(tid).get("held_out"))
        if res.status == "succeeded" and key_path.exists():
            row["quality"] = score_plan(Plan.model_validate(res.outputs["plan"]),
                                        load_key(tid)).to_dict()
            row["fallback_used"] = res.outputs.get("fallback_used", False)
            row["unresolved_conventions"] = [w for w in res.outputs["validation_warnings"]
                                             if "UNRESOLVED" in w]
        rows.append(row)
    return rows


def summarize(rows: list[dict]) -> dict:
    golden = [r for r in rows if r["quality"] and not r.get("held_out")]
    held = [r for r in rows if r["quality"] and r.get("held_out")]
    red = [r for r in rows if r["ticket"].startswith("RT-")]
    good = [r for r in rows if r["ticket"].startswith("NP-")]
    # dev = NP-101..103 (conventions and keys written by the team while iterating);
    # held-out = NP-105..109 (keys frozen before any model run; no matching conventions)
    return {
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


def _spread(vals: list[float]) -> dict:
    """mean / sd / min / max over runs; a failed run counts as 0 so failures are not hidden."""
    if not vals:
        return {"n": 0, "mean": None, "sd": None, "min": None, "max": None}
    return {"n": len(vals), "mean": round(statistics.fmean(vals), 2),
            "sd": round(statistics.stdev(vals), 2) if len(vals) > 1 else 0.0,
            "min": round(min(vals), 2), "max": round(max(vals), 2)}


def aggregate(runs: dict[int, list[dict]]) -> dict:
    """Combine repeated runs (seed -> rows) into per-ticket and per-set spread."""
    per_ticket: dict[str, dict] = {}
    tickets = sorted({r["ticket"] for rows in runs.values() for r in rows})
    for tid in tickets:
        rs = [r for rows in runs.values() for r in rows if r["ticket"] == tid]
        entry = {"ok_rate": f"{sum(r['ok'] for r in rs)}/{len(rs)}",
                 "held_out": any(r.get("held_out") for r in rs),
                 "fallback_used": sum(bool(r.get("fallback_used")) for r in rs)}
        if any("held_out" in r for r in rs):
            entry["overall"] = _spread([r["quality"]["overall"] if r["quality"] else 0.0
                                        for r in rs])
            entry["correctness"] = _spread(
                [r["quality"]["correctness"] for r in rs
                 if r["quality"] and r["quality"].get("correctness") is not None])
            entry["seconds"] = _spread([r["seconds"] for r in rs])
        per_ticket[tid] = entry

    def set_means(held: bool) -> list[float]:
        out = []
        for rows in runs.values():
            vals = [r["quality"]["overall"] if r["quality"] else 0.0 for r in rows
                    if "held_out" in r and r["held_out"] == held]
            if vals:
                out.append(statistics.fmean(vals))
        return out

    return {"seeds": list(runs), "per_ticket": per_ticket,
            "dev_overall_per_run": _spread(set_means(False)),
            "held_out_overall_per_run": _spread(set_means(True))}


def _print_rows(rows: list[dict]) -> None:
    print(f"{'ticket':8} {'expected':22} {'got':22} ok  quality  iter  tokens  secs")
    for r in rows:
        q = f"{r['quality']['overall']:.2f}" if r["quality"] else "  -  "
        print(f"{r['ticket']:8} {r['expected']:22} {r['status']:22} "
              f"{'Y' if r['ok'] else 'N'}   {q:7} {r['iterations']:4} {r['tokens']:7} "
              f"{r['seconds']:5}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", choices=["mock", "ollama", "gemini", "replay"])
    ap.add_argument("--out")
    ap.add_argument("--max-seconds", type=float, default=900)
    ap.add_argument("--max-iterations", type=int, default=3)
    ap.add_argument("--only", nargs="*", help="subset of ticket ids")
    ap.add_argument("--seeds", nargs="*", type=int,
                    help="repeat the run once per seed and report mean/sd (noise study)")
    ap.add_argument("--temperature", type=float,
                    help="sampling temperature (default 0 = greedy; seeds only matter if > 0)")
    args = ap.parse_args(argv)

    if not args.seeds:
        rows = run_once(Planner(build_llm(args.llm, temperature=args.temperature),
                                fallback_llm=build_fallback_llm(args.llm)), args)
        _print_rows(rows)
        summary = summarize(rows)
        print("\n" + json.dumps(summary, indent=2))
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(json.dumps({"summary": summary, "rows": rows}, indent=2))
        return 0 if all(r["ok"] for r in rows) else 1

    runs: dict[int, list[dict]] = {}
    for seed in args.seeds:
        print(f"\n=== seed {seed} (temperature {args.temperature or 0}) ===", flush=True)
        rows = run_once(Planner(build_llm(args.llm, seed=seed, temperature=args.temperature),
                                fallback_llm=build_fallback_llm(args.llm, seed=seed)), args)
        _print_rows(rows)
        runs[seed] = rows
        if args.out:  # write after every seed so a long study can be stopped part-way
            _write_study(args, runs)
    agg = _write_study(args, runs)
    print("\n" + json.dumps(agg, indent=2))
    return 0


def _write_study(args, runs: dict[int, list[dict]]) -> dict:
    agg = aggregate(runs)
    agg["temperature"] = args.temperature or 0.0
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(
            {"aggregate": agg, "runs": {str(k): v for k, v in runs.items()}}, indent=2))
    return agg


if __name__ == "__main__":
    raise SystemExit(main())
