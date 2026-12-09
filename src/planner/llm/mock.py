"""Mock LLM: canned responses keyed by tag, so tests and CI run offline at zero cost."""
from __future__ import annotations

import json
from collections import defaultdict, deque
from pathlib import Path

from planner import resources
from planner.llm.base import LLMError, LLMResponse

# Marker for "use the default folder", resolved when the mock is built so that
# PLANNER_FIXTURES_DIR set after import still counts. Pass None for no files at all.
DEFAULT_DIR = Path("<planner default fixtures>")


class MockLLM:
    """Responses come from `responses` (tag -> list of replies, consumed in order; the last one
    repeats) or from `<dir>/<stage>__<ticket>.json` files when the tag is not in memory."""

    model = "mock"

    def __init__(self, responses: dict[str, list[str | dict]] | None = None,
                 fixtures_dir: Path | None = DEFAULT_DIR):
        self._queues: dict[str, deque] = defaultdict(deque)
        for tag, replies in (responses or {}).items():
            self._queues[tag].extend(replies)
        self.fixtures_dir = (resources.fixtures_dir("mock_llm") if fixtures_dir == DEFAULT_DIR
                             else fixtures_dir)
        self.calls: list[dict] = []

    def complete(self, system: str, user: str, *, json_schema: dict | None = None,
                 tag: str = "") -> LLMResponse:
        self.calls.append({"tag": tag, "system": system, "user": user})
        q = self._queues.get(tag)
        if q:
            reply = q.popleft() if len(q) > 1 else q[0]
        else:
            reply = self._from_file(tag)
        text = reply if isinstance(reply, str) else json.dumps(reply)
        return LLMResponse(text=text, prompt_tokens=len(system + user) // 4,
                           completion_tokens=len(text) // 4, model=self.model)

    def _from_file(self, tag: str) -> str:
        if self.fixtures_dir is None:
            raise LLMError(f"MockLLM has no response for tag {tag!r}")
        stage, _, ticket = tag.partition(":")
        path = self.fixtures_dir / f"{stage}__{ticket}.json"
        if stage == "repair" and not path.exists():
            # No recorded repair: answer like a model that cannot fix it, with the same plan.
            # Soft issues (e.g. paths that only exist in another repo) then end as warnings.
            path = self.fixtures_dir / f"plan__{ticket}.json"
        if not path.exists():
            raise LLMError(f"MockLLM has no response for tag {tag!r} ({path.name} missing)")
        return path.read_text()
