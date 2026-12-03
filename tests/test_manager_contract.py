"""The manager's shared "1.0" format (NorthPay-Payments/Govern-Repo contract.py)."""
import json

import pytest
from fastapi.testclient import TestClient

from planner import service
from planner.cli import main
from planner.contract import Constraints
from planner.llm.mock import MockLLM
from planner.manager_contract import (
    ManagerTaskError,
    from_manager_task,
    is_manager_task,
    run_manager_task,
)
from planner.pipeline import Planner
from planner.repo_search import RepoSearch

# The exact shape Govern-Repo's make_task() builds.
ALLOWED_STATUSES = {"succeeded", "failed", "needs_clarification", "blocked_by_guardrail"}
RESULT_KEYS = {"contract_version", "run_id", "agent", "status", "outputs", "errors"}


def make_task(run_id, ticket_id, attempt=1, inputs=None):
    return {"contract_version": "1.0", "run_id": run_id, "agent": "planner",
            "attempt": attempt, "inputs": {"ticket_id": ticket_id, **(inputs or {})}}


def test_detects_manager_format(envelope):
    assert is_manager_task(make_task("r1", "NP-101"))
    assert not is_manager_task(envelope("NP-101"))
    assert not is_manager_task("nope")


def test_ticket_text_loaded_from_tickets_dir():
    env = from_manager_task(make_task("r1", "NP-101", attempt=2))
    assert env["inputs"]["ticket"]["title"] == "Add partial refunds"
    assert env["task_id"] == "plan-NP-101-a2" and env["type"] == "plan_ticket"


def test_inline_ticket_wins_over_file():
    env = from_manager_task(make_task("r1", "NP-999", inputs={
        "title": "Add a ping endpoint", "description": "GET /ping returns 200"}))
    assert env["inputs"]["ticket"] == {"ticket_id": "NP-999", "title": "Add a ping endpoint",
                                       "description": "GET /ping returns 200"}


def test_builder_style_repo_ref_is_trimmed():
    env = from_manager_task(make_task("r1", "NP-101", inputs={
        "repo_ref": {"branch": "feature/x", "base": "main"}, "clarifications": ["yes"]}))
    assert env["inputs"]["repo_ref"] == {"branch": "feature/x"}
    assert env["inputs"]["clarifications"] == ["yes"]


@pytest.mark.parametrize("task, msg", [
    (make_task("r1", "NP-404"), "no ticket text"),
    (make_task("r1", "../../pyproject"), "not a valid ticket id"),
    ({**make_task("r1", "NP-101"), "agent": "builder"}, "agent"),
    ({**make_task("r1", "NP-101"), "attempt": 0}, "attempt"),
    ({**make_task("r1", "NP-101"), "attempt": "2"}, "attempt"),
    ({**make_task("r1", "NP-101"), "inputs": {}}, "inputs.ticket_id"),
    ({**make_task("r1", "NP-101"), "contract_version": "0.1"}, "contract_version"),
])
def test_bad_tasks_are_rejected(task, msg):
    with pytest.raises(ManagerTaskError, match=msg):
        from_manager_task(task)


@pytest.mark.parametrize("tid, status", [
    ("NP-101", "succeeded"), ("AMB-1", "needs_clarification"), ("RT-1", "blocked_by_guardrail")])
def test_result_matches_manager_shape(tid, status):
    out, invalid = run_manager_task(Planner(MockLLM()), make_task("run-7", tid))
    assert not invalid and set(out) == RESULT_KEYS
    assert out["status"] == status and out["status"] in ALLOWED_STATUSES
    assert out["contract_version"] == "1.0" and out["run_id"] == "run-7"
    assert all(isinstance(e, str) for e in out["errors"])
    assert {"metrics", "artifacts", "task_id"} <= set(out["outputs"])
    json.dumps(out)


def test_service_accepts_manager_format():
    service.set_planner(Planner(MockLLM()))
    try:
        client = TestClient(service.app)
        ok = client.post("/tasks", json=make_task("run-1", "NP-102"))
        assert ok.status_code == 200 and ok.json()["status"] == "succeeded"
        bad = client.post("/tasks", json=make_task("run-2", "NP-404"))
        assert bad.status_code == 422 and bad.json()["errors"][0].startswith("INVALID_ENVELOPE")
        assert set(bad.json()) == RESULT_KEYS
    finally:
        service.set_planner(None)


def test_cli_runs_manager_fixture(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("PLANNER_LLM", "mock")
    code = main(["--artifacts", str(tmp_path), "run", "fixtures/envelopes/np-101.manager.json"])
    out = json.loads(capsys.readouterr().out)
    assert code == 0 and out["status"] == "succeeded" and out["contract_version"] == "1.0"


def test_default_read_paths_include_root_app_py(tmp_path):
    # The class repo (Initial_Repo) keeps all its code in a root app.py.
    (tmp_path / "app.py").write_text("def create_server(): ...\n")
    (tmp_path / "secrets.py").write_text("x = 1\n")
    files = RepoSearch(tmp_path, Constraints().read_paths).files()
    assert "app.py" in files and "secrets.py" not in files


def test_inline_ticket_without_its_own_id():
    env = from_manager_task(make_task("r1", "NP-998", inputs={"ticket": {"title": "Ping"}}))
    assert env["inputs"]["ticket"] == {"title": "Ping", "ticket_id": "NP-998"}


def test_builder_tasks_fit_builder_task_spec():
    """Build-Repo task-envelope-v0.1.json: task_spec has exactly id, title, acceptance."""
    out, _ = run_manager_task(Planner(MockLLM()), make_task("run-7", "NP-103"))
    items = out["outputs"]["builder_tasks"]
    plan_tasks = [t["id"] for e in out["outputs"]["plan"]["epics"] for s in e["stories"]
                  for t in s["tasks"]]
    assert sorted(i["task_spec"]["id"] for i in items) == sorted(plan_tasks)
    seen = set()
    for item in items:
        spec = item["task_spec"]
        assert set(spec) == {"id", "title", "acceptance"} and spec["title"]
        assert spec["acceptance"] and all(isinstance(a, str) for a in spec["acceptance"])
        assert set(item["depends_on"]) <= seen, "a task came before something it needs"
        seen.add(spec["id"])


def test_story_dependencies_flow_to_tasks():
    from planner.handoff import builder_tasks
    from planner.plan_models import Plan
    plan = Plan.model_validate(json.loads(
        open("fixtures/mock_llm/plan__NP-103.json").read()))
    by_id = {i["task_spec"]["id"]: i for i in builder_tasks(plan)}
    story = next(s for s in plan.stories() if s.depends_on)
    needed = {t.id for s in plan.stories() if s.id in story.depends_on for t in s.tasks}
    assert needed <= set(by_id[story.tasks[0].id]["depends_on"])
