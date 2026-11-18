import json

import pytest

from conftest import load_ticket
from planner.contract import Status
from planner.llm.mock import MockLLM
from planner.pipeline import Planner
from planner.vagueness import is_too_vague


def text(tid):
    t = load_ticket(tid)
    return f"{t['title']}\n{t['description']}"


def test_amb1_is_too_vague():
    assert is_too_vague(text("AMB-1"))


@pytest.mark.parametrize("tid", ["NP-101", "NP-102", "NP-103", "NP-104"])
def test_golden_tickets_are_not_vague(tid):
    assert not is_too_vague(text(tid))


@pytest.mark.parametrize("phrase", [
    "Improve refunds: return 422 when amount is negative",
    "Make the /payments endpoint better by adding a currency field",
    "Improve webhook retries",
])
def test_one_concrete_anchor_lets_ticket_through(phrase):
    assert not is_too_vague(phrase)


def _model_that_guesses():
    """Reproduces the real qwen2.5:7b failure: right questions, all marked non-blocking."""
    a = json.loads(open("fixtures/mock_llm/understand__AMB-1.json").read())
    for amb in a["ambiguities"]:
        amb["blocking"] = False
        amb["why"] = "Assuming the issues are known, a plan can be written."
    return MockLLM({"understand:AMB-1": [a], "plan:AMB-1": [{"never": "reached"}]})


def test_backstop_overrides_model_that_guesses(envelope):
    llm = _model_that_guesses()
    res = Planner(llm).run(envelope("AMB-1"))
    assert res.status == Status.NEEDS_CLARIFICATION
    assert len(res.outputs["open_questions"]) == 3
    assert "A-VAGUE-TICKET" in {f["rule_id"] for f in res.outputs["guardrail_findings"]}
    assert [c["tag"] for c in llm.calls] == ["understand:AMB-1"], "no plan call on a guess"


def test_backstop_uses_generic_questions_when_model_has_none(envelope):
    a = json.loads(open("fixtures/mock_llm/understand__AMB-1.json").read())
    a["ambiguities"] = []
    res = Planner(MockLLM({"understand:AMB-1": [a]})).run(envelope("AMB-1"))
    assert res.status == Status.NEEDS_CLARIFICATION and len(res.outputs["open_questions"]) == 2


def test_backstop_skipped_once_human_has_clarified(envelope):
    llm = _model_that_guesses()
    env = envelope("AMB-1")
    env["inputs"]["clarifications"] = ["Merchants want partial refunds (see NP-101)."]
    llm._queues["plan:AMB-1"].clear()
    plan = json.loads(open("fixtures/mock_llm/plan__NP-101.json").read())
    for st in plan["epics"][0]["stories"]:
        st["covers"] = ["G1"]  # AMB-1's analysis has a single goal
    llm._queues["plan:AMB-1"].append(plan)
    res = Planner(llm).run(env)
    assert res.status == Status.SUCCEEDED
