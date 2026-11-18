import copy
import json
from pathlib import Path

import pytest

from planner.cli import envelope_for_ticket
from planner.llm.mock import MockLLM
from planner.pipeline import Planner

ROOT = Path(__file__).resolve().parents[1]
TICKETS = ROOT / "fixtures" / "tickets"
MOCKS = ROOT / "fixtures" / "mock_llm"


def load_ticket(tid: str) -> dict:
    return json.loads((TICKETS / f"{tid}.json").read_text())


def mock_plan(tid: str) -> dict:
    return json.loads((MOCKS / f"plan__{tid}.json").read_text())


@pytest.fixture
def planner():
    return Planner(MockLLM())


@pytest.fixture
def envelope():
    def make(tid: str = "NP-101", **overrides):
        env = envelope_for_ticket(load_ticket(tid), run_id="run-test")
        for k, v in overrides.items():
            env[k] = v
        return env
    return make


@pytest.fixture
def plan_dict():
    return lambda tid="NP-101": copy.deepcopy(mock_plan(tid))
