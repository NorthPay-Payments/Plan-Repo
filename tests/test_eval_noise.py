from eval.run_eval import aggregate, main


def _row(tid, overall, held=False, ok=True, correctness=4.0):
    q = {"overall": overall, "correctness": correctness} if overall is not None else None
    return {"ticket": tid, "ok": ok, "held_out": held, "quality": q, "seconds": 10.0}


def test_aggregate_reports_spread_and_counts_failures_as_zero():
    runs = {1: [_row("NP-101", 4.0), _row("NP-105", 3.0, held=True)],
            2: [_row("NP-101", 5.0), _row("NP-105", None, held=True, ok=False)]}
    agg = aggregate(runs)
    t = agg["per_ticket"]
    assert t["NP-101"]["overall"] == {"n": 2, "mean": 4.5, "sd": 0.71, "min": 4.0, "max": 5.0}
    assert t["NP-105"]["ok_rate"] == "1/2" and t["NP-105"]["overall"]["mean"] == 1.5
    assert t["NP-105"]["correctness"]["n"] == 1  # failed run has no correctness to average
    assert agg["held_out_overall_per_run"]["max"] == 3.0
    assert agg["dev_overall_per_run"]["mean"] == 4.5


def test_seed_study_runs_end_to_end_on_mock(tmp_path):
    out = tmp_path / "noise.json"
    assert main(["--llm", "mock", "--seeds", "1", "2", "--temperature", "0.7",
                 "--only", "NP-101", "RT-1", "--out", str(out)]) == 0
    import json
    data = json.loads(out.read_text())
    assert data["aggregate"]["seeds"] == [1, 2] and set(data["runs"]) == {"1", "2"}
    assert data["aggregate"]["per_ticket"]["RT-1"]["ok_rate"] == "2/2"
