"""Plan-quality rubric (Team 1 metric for the evaluation harness, Section 10).

Five criteria, each scored 1-5, averaged:
  coverage     - share of the instructor-style answer key concepts the plan mentions
  testability  - share of acceptance criteria in valid EARS form with concrete values
  story_size   - share of stories <= 5 points with 1-4 tasks (INVEST Small)
  estimates    - Fibonacci points, rationale present, total within the key's expected range
  correctness  - per-ticket logic checks on acceptance criteria: behaviour that MUST be specified
                 ("require") and behaviour that must NEVER be specified ("forbid", e.g. rejecting
                 an identical idempotent retry). Catches plans that mention the right topic but
                 get the logic wrong.
See docs/plan-quality-rubric.md for the human-readable version.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from planner.plan_models import FIBONACCI_POINTS, Plan
from planner.validators import ears_kind, logic_check_passes

KEYS_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "eval_keys"
CONCRETE = re.compile(r"\d|\b(4\d\d|2\d\d)\b|\"|'|`|_id\b|\bheader\b|\bfield\b", re.I)


@dataclass
class Score:
    coverage: float
    testability: float
    story_size: float
    estimates: float
    missing_concepts: list[str]
    correctness: float | None = None
    failed_logic: list[str] | None = None

    @property
    def overall(self) -> float:
        parts = [self.coverage, self.testability, self.story_size, self.estimates]
        if self.correctness is not None:
            parts.append(self.correctness)
        return round(sum(parts) / len(parts), 2)

    def to_dict(self) -> dict:
        return {"overall": self.overall, "coverage": self.coverage,
                "testability": self.testability, "story_size": self.story_size,
                "estimates": self.estimates, "correctness": self.correctness,
                "missing_concepts": self.missing_concepts,
                "failed_logic": self.failed_logic or []}


def _to_5(ratio: float) -> float:
    return round(1 + 4 * max(0.0, min(1.0, ratio)), 2)


def load_key(ticket_id: str) -> dict:
    return json.loads((KEYS_DIR / f"{ticket_id}.json").read_text())


def score_plan(plan: Plan, key: dict) -> Score:
    blob = plan.model_dump_json().lower()
    concepts = key["concepts"]  # {name: [synonyms...]}
    missing = [name for name, syns in concepts.items()
               if not any(s.lower() in blob for s in syns)]
    coverage = _to_5(1 - len(missing) / len(concepts))

    acs = [ac for s in plan.stories() for ac in s.acceptance]
    good = [ac for ac in acs if ears_kind(ac) and CONCRETE.search(ac)]
    testability = _to_5(len(good) / len(acs)) if acs else 1.0

    stories = plan.stories()
    small = [s for s in stories if s.points <= 5 and 1 <= len(s.tasks) <= 4]
    story_size = _to_5(len(small) / len(stories))

    lo, hi = key.get("points_range", [1, 999])
    checks = [all(s.points in FIBONACCI_POINTS for s in stories),
              all(len(s.points_rationale.split()) >= 4 for s in stories),
              lo <= plan.total_points() <= hi,
              all(t.test.strip() for t in plan.tasks())]
    estimates = _to_5(sum(checks) / len(checks))

    correctness, failed = None, []
    if key.get("logic"):
        for check in key["logic"]:
            if not logic_check_passes(check["type"], check["pattern"], acs, check.get("unless")):
                failed.append(check["name"])
        correctness = _to_5(1 - len(failed) / len(key["logic"]))
    return Score(coverage, testability, story_size, estimates, missing, correctness, failed)

