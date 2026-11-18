import pytest
from eval.rubric import load_key, score_plan

from planner.plan_models import Plan


@pytest.mark.parametrize("tid", ["NP-101", "NP-102", "NP-103"])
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
