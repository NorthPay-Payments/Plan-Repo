"""Where the planner finds its bundled data: mock LLM replies, sample tickets, the sandbox repo.

First match wins:
  1. an environment variable, if set (see below)
  2. the source checkout (`fixtures/...`, `sandbox/...`): a clone or `pip install -e .`
  3. the copy packaged inside the wheel (`planner/_fixtures`, `planner/_sandbox`):
     a plain `pip install` from git or PyPI-style wheels

Environment variables:
  PLANNER_FIXTURES_DIR  a folder laid out like `fixtures/` (holds `mock_llm/` and `tickets/`)
  PLANNER_TICKETS_DIR   tickets folder only; wins over PLANNER_FIXTURES_DIR for tickets
  NORTHPAY_REPO_PATH    the repository to plan against (read in pipeline.Planner)
"""
from __future__ import annotations

import os
from pathlib import Path

_PACKAGE = Path(__file__).resolve().parent
_CHECKOUT = _PACKAGE.parents[1]  # src/planner -> repo root (only meaningful in a checkout)


def _first_existing(*candidates: Path) -> Path:
    for path in candidates:
        if path.is_dir():
            return path
    return candidates[0]  # nothing found: return the expected place so errors name it


def fixtures_dir(name: str) -> Path:
    """`name` is a subfolder of fixtures/, e.g. "mock_llm" or "tickets"."""
    env = os.getenv("PLANNER_FIXTURES_DIR")
    if env:
        return Path(env) / name
    return _first_existing(_CHECKOUT / "fixtures" / name, _PACKAGE / "_fixtures" / name)


def tickets_dir() -> Path:
    env = os.getenv("PLANNER_TICKETS_DIR")
    return Path(env) if env else fixtures_dir("tickets")


def sandbox_repo() -> Path:
    return _first_existing(_CHECKOUT / "sandbox" / "northpay-sandbox-api",
                           _PACKAGE / "_sandbox" / "northpay-sandbox-api")
