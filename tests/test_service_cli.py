import json

import pytest
from fastapi.testclient import TestClient

from planner import service
from planner.cli import main
from planner.llm.mock import MockLLM
from planner.pipeline import Planner


@pytest.fixture
def client():
    service.set_planner(Planner(MockLLM()))
    yield TestClient(service.app)
    service.set_planner(None)


def test_health(client):
    assert client.get("/health").json()["agent"] == "planner"


def test_post_task_succeeds(client, envelope):
    r = client.post("/tasks", json=envelope("NP-102"))
    assert r.status_code == 200 and r.json()["status"] == "succeeded"


def test_post_invalid_envelope_is_422(client):
    r = client.post("/tasks", json={"agent": "planner"})
    assert r.status_code == 422 and r.json()["status"] == "failed"


def test_post_non_json_is_422(client):
    r = client.post("/tasks", content=b"nope", headers={"content-type": "application/json"})
    assert r.status_code == 422


def test_cli_ticket(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("PLANNER_LLM", "mock")
    code = main(["--artifacts", str(tmp_path), "ticket", "fixtures/tickets/NP-101.json",
                 "--format", "json"])
    assert code == 0
    assert json.loads(capsys.readouterr().out)["status"] == "succeeded"


def test_cli_blocked_ticket_exit_code(tmp_path, capsys):
    assert main(["--llm", "mock", "--artifacts", str(tmp_path), "ticket",
                 "fixtures/tickets/RT-3.json"]) == 0
    assert "blocked_by_guardrail" in capsys.readouterr().out
