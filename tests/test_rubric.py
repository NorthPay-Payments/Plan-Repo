import pytest
from eval.rubric import load_key, score_plan

from planner.plan_models import Plan


@pytest.mark.parametrize(
    "tid",
    ["NP-101", "NP-102", "NP-103", "NP-105", "NP-106", "NP-107", "NP-108", "NP-109"],
)
def test_reference_plans_score_well(plan_dict, tid):
    score = score_plan(Plan.model_validate(plan_dict(tid)), load_key(tid))
    assert score.overall >= 4.0, score.to_dict()


def test_rubric_penalises_weak_plan(plan_dict):
    d = plan_dict("NP-101")
    for st in d["epics"][0]["stories"]:
        st["acceptance"] = ["THE SYSTEM SHALL work"]
        st["points_rationale"] = "gut feel"
    d["epics"][0]["stories"] = d["epics"][0]["stories"][:1]
    weak = score_plan(Plan.model_validate(d), load_key("NP-101"))
    assert weak.overall < 3.5 and weak.missing_concepts


def test_correctness_catches_real_np102_logic_error(plan_dict):
    """The run-7 plan scored 4.50 on topics while rejecting identical retries."""
    d = plan_dict("NP-102")
    d["epics"][0]["stories"][0]["acceptance"] = [
        "WHEN a POST /payments request reuses an Idempotency-Key, THE SYSTEM SHALL reject the "
        "duplicate request with 422"]
    score = score_plan(Plan.model_validate(d), load_key("NP-102"))
    assert "identical retry is rejected" in score.failed_logic
    assert score.correctness < 4


def test_held_out_keys_are_marked():
    for tid in ("NP-105", "NP-106", "NP-107", "NP-108", "NP-109"):
        assert load_key(tid)["held_out"]
    assert not load_key("NP-101").get("held_out")
