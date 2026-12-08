import pytest

from planner.plan_models import Plan
from planner.validators import (
    check_paths,
    ears_kind,
    errors_only,
    normalize_dependencies,
    validate_plan,
)


@pytest.mark.parametrize("ac, kind", [
    ("WHEN a refund is created, THE SYSTEM SHALL return 201", "event"),
    ("WHEN refund > captured amount THE SYSTEM SHALL return 422", "event"),
    ("IF the payment is missing, THEN THE SYSTEM SHALL return 404", "unwanted"),
    ("WHILE a key is in flight, THE SYSTEM SHALL return 409", "state"),
    ("WHERE webhooks are enabled, THE SYSTEM SHALL sign payloads", "optional"),
    ("THE SYSTEM SHALL store cents", "ubiquitous"),
    ("Refunds should work", None),
    ("The refund endpoint returns 201", None),
])
def test_ears_kinds(ac, kind):
    assert ears_kind(ac) == kind


@pytest.mark.parametrize("tid", ["NP-101", "NP-102", "NP-103", "NP-104"])
def test_golden_mock_plans_are_valid(plan_dict, tid):
    plan = Plan.model_validate(plan_dict(tid))
    assert errors_only(validate_plan(plan, tid)) == []


def _issues(plan_dict, mutate):
    d = plan_dict()
    mutate(d)
    return [str(i) for i in errors_only(validate_plan(Plan.model_validate(d), "NP-101"))]


def s(d, i=0):
    return d["epics"][0]["stories"][i]


@pytest.mark.parametrize("mutate, expected", [
    (lambda d: s(d).update(text="Refund things."), "As a <role>"),
    (lambda d: s(d).update(points=4), "not in"),
    (lambda d: s(d).update(points=13), "too large"),
    (lambda d: s(d).update(acceptance=["Refunds should work"]), "not EARS"),
    (lambda d: s(d, 1).update(id="S1.1"), "duplicate id"),
    (lambda d: s(d).update(depends_on=["S9.9"]), "not a story id"),
    (lambda d: s(d)["tasks"][0].update(depends_on=["T9.9.9"]), "not a task id"),
    (lambda d: s(d).update(depends_on=["S1.3"]), "cycle"),
    (lambda d: d.update(ticket_id="NP-999"), "ticket_id"),
])
def test_validator_catches_defects(plan_dict, mutate, expected):
    assert any(expected in msg for msg in _issues(plan_dict, mutate))


def test_story_depending_on_task_is_normalised(plan_dict):
    """Real qwen2.5:7b slip on NP-102: story depends_on listed task ids."""
    d = plan_dict()
    s(d, 1)["depends_on"] = ["T1.1.1", "T1.1.2", "T1.2.1"]  # T1.2.1 is S1.2's own task
    plan = Plan.model_validate(d)
    notes = normalize_dependencies(plan)
    assert plan.epics[0].stories[1].depends_on == ["S1.1"]
    assert len(notes) == 3
    assert errors_only(validate_plan(plan, "NP-101")) == []


REQS = {"G1": "refund part of a payment", "C1": "never over-refund", "C2": "exact money",
        "C3": "only captured payments"}


def test_uncovered_requirement_is_an_error(plan_dict):
    d = plan_dict()
    for st in d["epics"][0]["stories"]:
        st["covers"] = [c for c in st["covers"] if c != "C3"]
    msgs = [str(i) for i in errors_only(validate_plan(Plan.model_validate(d), "NP-101", REQS))]
    assert any("C3" in m and "not covered" in m for m in msgs)


def test_unknown_covers_id_is_an_error(plan_dict):
    d = plan_dict()
    s(d)["covers"].append("C9")
    msgs = [str(i) for i in errors_only(validate_plan(Plan.model_validate(d), "NP-101", REQS))]
    assert any("unknown requirement 'C9'" in m for m in msgs)


@pytest.mark.parametrize("ac", [
    "THE SYSTEM SHALL store the idempotency key in a secure manner",
    "IF the key is reused, THEN THE SYSTEM SHALL reject the request",
])
def test_non_concrete_criterion_is_a_reviewer_warning(plan_dict, ac):
    d = plan_dict()
    s(d)["acceptance"] = [ac]
    issues = validate_plan(Plan.model_validate(d), "NP-101")
    assert errors_only(issues) == []
    assert any("not testable" in str(i) and i.severity == "warning" for i in issues)


@pytest.mark.parametrize("ac", [
    "IF the key is reused with a different body, THEN THE SYSTEM SHALL return 422",
    "WHEN a request repeats the Idempotency-Key header, THE SYSTEM SHALL replay the response",
    "THE SYSTEM SHALL store amount_cents as an integer",
])
def test_concrete_criterion_passes(plan_dict, ac):
    d = plan_dict()
    s(d)["acceptance"] = [ac]
    msgs = [str(i) for i in validate_plan(Plan.model_validate(d), "NP-101")]
    assert not any("not testable" in m for m in msgs)


def test_runaway_dependency_list_is_rejected_by_schema(plan_dict):
    """Real qwen2.5:7b failure: depends_on = ["S1.1.1", "S1.1.2", ... ] forever."""
    from pydantic import ValidationError
    d = plan_dict()
    s(d)["depends_on"] = [f"S1.1.{i}" for i in range(1, 50)]
    with pytest.raises(ValidationError):
        Plan.model_validate(d)


def test_schema_exposes_generation_limits():
    schema = Plan.model_json_schema()
    story = schema["$defs"]["Story"]["properties"]
    assert story["depends_on"]["maxItems"] == 5
    assert "covers" in schema["$defs"]["Story"]["required"]


def test_invented_dependency_ids_are_dropped(plan_dict):
    """Real qwen2.5:7b output: depends_on ["S1.1.1", "S1.1.2", ...] (ids that do not exist)."""
    d = plan_dict()
    s(d)["depends_on"] = ["S1.1.1", "S1.1.2", "S1.1.3"]
    s(d)["tasks"][0]["depends_on"] = ["T7.7.7"]
    plan = Plan.model_validate(d)
    notes = normalize_dependencies(plan)
    assert plan.epics[0].stories[0].depends_on == []
    assert plan.epics[0].stories[0].tasks[0].depends_on == []
    assert len(notes) == 4
    assert errors_only(validate_plan(plan, "NP-101")) == []


def test_vague_extra_criterion_is_only_a_warning(plan_dict):
    """Real qwen2.5:7b output: 4 good criteria plus 'log ... in a secure manner'."""
    d = plan_dict()
    s(d)["acceptance"] = s(d)["acceptance"] + [
        "THE SYSTEM SHALL log the refund request and its outcome in a secure manner"]
    issues = validate_plan(Plan.model_validate(d), "NP-101")
    assert errors_only(issues) == []
    assert any("not testable" in str(i) and i.severity == "warning" for i in issues)


def test_if_without_then_is_normalised(plan_dict):
    """Real gemini-3.1-flash-lite slip on NP-103."""
    from planner.validators import normalize_ears
    d = plan_dict()
    s(d)["acceptance"] = ["IF the audit log write fails, THE SYSTEM SHALL return 500",
                          "IF the key is reused, THEN THE SYSTEM SHALL return 409"]
    plan = Plan.model_validate(d)
    notes = normalize_ears(plan)
    acs = plan.epics[0].stories[0].acceptance
    assert acs[0] == "IF the audit log write fails, THEN THE SYSTEM SHALL return 500"
    assert acs[1] == "IF the key is reused, THEN THE SYSTEM SHALL return 409"
    assert len(notes) == 1 and ears_kind(acs[0]) == "unwanted"


def test_uncovered_requirement_hint_names_the_story_that_handles_it(plan_dict):
    """Real gemini-3.1-flash-lite slip on NP-101: same rule as G3 and C1, story listed only C1."""
    d = plan_dict()
    reqs = dict(REQS, G3="Ensure refund total does not exceed the captured amount")
    for st in d["epics"][0]["stories"]:
        st["covers"] = [c for c in st["covers"] if c != "G3"]
    s(d, 1)["acceptance"] = ["WHEN the refund total exceeds the captured amount by 1 cent, "
                             "THE SYSTEM SHALL return 422"]
    msgs = [str(i) for i in errors_only(validate_plan(Plan.model_validate(d), "NP-101", reqs))]
    g3 = next(m for m in msgs if "G3" in m and "not covered" in m)
    assert "Story S1.2 may already handle it" in g3 and "add G3 to S1.2.covers" in g3


def test_no_hint_when_nothing_matches(plan_dict):
    from planner.validators import likely_covering_story
    assert likely_covering_story("Rotate webhook signing secrets quarterly",
                                 Plan.model_validate(plan_dict())) is None


def _plan_with_paths(plan_dict, paths):
    plan = Plan.model_validate(plan_dict())
    plan.tasks()[0].paths = paths
    for task in plan.tasks()[1:]:
        task.paths = []
    return plan


@pytest.mark.parametrize("paths, bad", [
    (["app.py", "tests/test_api.py"], []),                      # existing files
    (["tests/test_refunds.py", "refunds.py"], []),              # new files in existing folders
    (["app/api.py"], ["app/api.py"]),                           # invented package
    (["alembic/versions/"], ["alembic/versions/"]),             # invented migrations folder
    (["tests"], []),                                            # an existing folder
])
def test_check_paths(plan_dict, paths, bad):
    issues = check_paths(_plan_with_paths(plan_dict, paths),
                         ["README.md", "app.py", "tests/test_api.py"])
    assert [i.message.split("'")[1] for i in issues] == bad
    assert all(i.where.startswith("paths:") for i in issues)


def test_check_paths_skipped_without_repo(plan_dict):
    assert check_paths(_plan_with_paths(plan_dict, ["anything/at/all.py"]), []) == []
