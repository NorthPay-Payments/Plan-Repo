"""Data folders resolve from env vars first, then the checkout, then the copy inside the wheel."""
from pathlib import Path

from planner import resources
from planner.llm.mock import MockLLM


def test_checkout_paths_used_when_no_env(monkeypatch):
    monkeypatch.delenv("PLANNER_FIXTURES_DIR", raising=False)
    monkeypatch.delenv("PLANNER_TICKETS_DIR", raising=False)
    assert (resources.fixtures_dir("mock_llm") / "plan__NP-101.json").is_file()
    assert (resources.tickets_dir() / "NP-101.json").is_file()
    assert (resources.sandbox_repo() / "app" / "main.py").is_file()


def test_fixtures_env_var_wins(monkeypatch, tmp_path):
    monkeypatch.setenv("PLANNER_FIXTURES_DIR", str(tmp_path))
    monkeypatch.delenv("PLANNER_TICKETS_DIR", raising=False)
    assert resources.fixtures_dir("mock_llm") == tmp_path / "mock_llm"
    assert resources.tickets_dir() == tmp_path / "tickets"
    # read when the mock is built, not at import
    assert MockLLM().fixtures_dir == tmp_path / "mock_llm"


def test_tickets_env_var_beats_fixtures_env_var(monkeypatch, tmp_path):
    monkeypatch.setenv("PLANNER_FIXTURES_DIR", str(tmp_path / "fx"))
    monkeypatch.setenv("PLANNER_TICKETS_DIR", str(tmp_path / "t"))
    assert resources.tickets_dir() == tmp_path / "t"


def test_packaged_copy_used_outside_a_checkout(monkeypatch, tmp_path):
    monkeypatch.delenv("PLANNER_FIXTURES_DIR", raising=False)
    monkeypatch.setattr(resources, "_CHECKOUT", tmp_path / "no-checkout")
    monkeypatch.setattr(resources, "_PACKAGE", tmp_path)
    (tmp_path / "_fixtures" / "mock_llm").mkdir(parents=True)
    assert resources.fixtures_dir("mock_llm") == tmp_path / "_fixtures" / "mock_llm"


def test_mock_with_no_files(monkeypatch):
    assert MockLLM(fixtures_dir=None).fixtures_dir is None
    assert MockLLM(fixtures_dir=Path("x")).fixtures_dir == Path("x")
