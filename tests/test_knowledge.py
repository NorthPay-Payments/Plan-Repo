import pytest

from conftest import load_ticket
from planner.knowledge import load_sections, render, retrieve
from planner.llm.mock import MockLLM
from planner.pipeline import Planner


def test_sections_parse():
    sections = load_sections()
    assert {s.title for s in sections} >= {"Money", "Refunds", "Idempotency", "Audit log",
                                          "Approvals", "Webhooks"}
    assert all(s.keywords and s.body for s in sections)


@pytest.mark.parametrize("tid, expected", [
    ("NP-101", {"Money", "Refunds"}),
    ("NP-102", {"Money", "Idempotency"}),
    ("NP-103", {"Audit log", "Approvals"}),
    ("NP-104", {"Webhooks"}),
])
def test_retrieval_picks_relevant_sections(tid, expected):
    t = load_ticket(tid)
    assert expected <= {s.title for s in retrieve(f"{t['title']} {t['description']}")}


def test_no_match_renders_placeholder():
    assert retrieve("rename a button colour") == []
    assert "no team conventions" in render([])


def test_conventions_reach_the_plan_prompt(envelope):
    llm = MockLLM()
    res = Planner(llm).run(envelope("NP-102"))
    plan_prompt = next(c["user"] for c in llm.calls if c["tag"] == "plan:NP-102")
    assert "Idempotency-Key" in plan_prompt and "### Idempotency" in plan_prompt
    assert "Idempotency" in res.outputs["conventions_used"]


def test_conventions_never_reach_the_understand_prompt(envelope):
    """Analysis must reflect the ticket alone, so open questions are not papered over."""
    llm = MockLLM()
    Planner(llm).run(envelope("NP-102"))
    assert "### Idempotency" not in llm.calls[0]["user"]


def test_webhook_retries_do_not_pull_in_idempotency_rules():
    """Regression: 'retries' in NP-104 matched the Idempotency section, and its executable
    checks then demanded payment-replay criteria from a webhook plan."""
    t = load_ticket("NP-104")
    titles = {s.title for s in retrieve(f"{t['title']} {t['description']} failed deliveries are "
                                        "retried; retries with exponential backoff")}
    assert "Idempotency" not in titles and "Webhooks" in titles


def test_checks_parse_and_are_hidden_from_prompt():
    secs = {s.title: s for s in load_sections()}
    assert {c.kind for c in secs["Idempotency"].checks} == {"require", "forbid"}
    assert secs["Audit log"].checks and secs["Approvals"].checks
    assert "check:" not in render(list(secs.values()))
