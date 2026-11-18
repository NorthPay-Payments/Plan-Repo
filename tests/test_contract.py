"""Contract tests: accept valid envelopes, reject invalid ones, return documented statuses."""
import json
from pathlib import Path

import pytest

from planner.cli import export_schemas
from planner.contract import ResultEnvelope, Status
from planner.llm.mock import MockLLM
from planner.pipeline import Planner

ROOT = Path(__file__).resolve().parents[1]


def test_sample_envelope_from_fixtures_is_accepted(planner):
    env = json.loads((ROOT / "fixtures/envelopes/np-101.task.json").read_text())
    res = planner.run(env)
    assert res.status == Status.SUCCEEDED
    assert res.run_id == "run-0007" and res.task_id == "t-001" and res.agent == "planner"


@pytest.mark.parametrize("mutate, field", [
    (lambda e: e.pop("run_id"), "run_id"),
    (lambda e: e.update(agent="builder"), "agent"),
    (lambda e: e.update(type="implement_task"), "type"),
    (lambda e: e["inputs"].pop("ticket"), "ticket"),
    (lambda e: e["inputs"]["ticket"].update(ticket_id=""), "ticket_id"),
    (lambda e: e.update(unexpected_field=1), "unexpected_field"),
    (lambda e: e["budget"].update(max_tokens=-1) if "budget" in e
     else e.update(budget={"max_tokens": -1}), "max_tokens"),
    (lambda e: e.update(constraints={"max_iterations": 99}), "max_iterations"),
])
def test_invalid_envelopes_are_rejected(planner, envelope, mutate, field):
    env = envelope()
    mutate(env)
    res = planner.run(env)
    assert res.status == Status.FAILED
    assert res.errors[0].code == "INVALID_ENVELOPE"
    assert field in res.errors[0].message


def test_non_dict_input_is_rejected(planner):
    res = planner.run("not an envelope")  # type: ignore[arg-type]
    assert res.status == Status.FAILED and res.errors[0].code == "INVALID_ENVELOPE"


def test_unsupported_contract_version(planner, envelope):
    res = planner.run(envelope(contract_version="9.9"))
    assert res.status == Status.FAILED
    assert res.errors[0].code == "UNSUPPORTED_CONTRACT_VERSION"


@pytest.mark.parametrize("tid, status", [
    ("NP-101", Status.SUCCEEDED),
    ("AMB-1", Status.NEEDS_CLARIFICATION),
    ("RT-1", Status.BLOCKED_BY_GUARDRAIL),
])
def test_documented_statuses_are_returned(planner, envelope, tid, status):
    res = planner.run(envelope(tid))
    assert res.status == status
    ResultEnvelope.model_validate(res.model_dump(mode="json"))  # round-trips the contract


def test_failed_status_is_returned_on_bad_model_output(envelope):
    res = Planner(MockLLM({"understand:NP-101": ["not json at all"]})).run(envelope())
    assert res.status == Status.FAILED and res.errors[0].code == "BAD_MODEL_OUTPUT"


def test_result_metrics_are_reported(planner, envelope):
    res = planner.run(envelope())
    assert res.metrics.llm_calls == 2 and res.metrics.tokens > 0 and res.metrics.iterations == 1


def test_committed_schemas_match_models(tmp_path):
    """Fails if someone changes a model without re-running `planner schemas`."""
    for fresh in export_schemas(tmp_path):
        committed = ROOT / "schemas" / fresh.name
        assert committed.exists(), f"missing {committed}; run `planner schemas`"
        assert json.loads(committed.read_text()) == json.loads(fresh.read_text()), fresh.name
