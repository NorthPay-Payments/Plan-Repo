"""Record/replay cache: save real model replies to disk and replay them for repeatable runs."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from planner.llm.base import LLMClient, LLMError, LLMResponse

# Replies recorded before seeds/temperature were configurable used these settings; keeping them
# out of the cache key keeps those recordings valid.
DEFAULT_SAMPLING = {"temperature": 0.0, "seed": 7}


class RecordReplayLLM:
    """mode='record': call inner client on a miss and save; mode='replay': never call out."""

    def __init__(self, inner: LLMClient | None, cache_dir: str | Path, mode: str = "record",
                 model: str | None = None, sampling: dict | None = None):
        if mode not in {"record", "replay"}:
            raise ValueError("mode must be 'record' or 'replay'")
        if mode == "record" and inner is None:
            raise ValueError("record mode needs an inner client")
        self.inner, self.mode = inner, mode
        self.cache_dir = Path(cache_dir)
        self.model = inner.model if inner else (model or "replay")
        self.sampling = getattr(inner, "sampling", None) or sampling or DEFAULT_SAMPLING

    def _key(self, system: str, user: str, json_schema: dict | None) -> str:
        parts = [self.model, system, user, json_schema]
        if self.sampling != DEFAULT_SAMPLING:
            parts.append(self.sampling)
        blob = json.dumps(parts, sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()[:24]

    def complete(self, system: str, user: str, *, json_schema: dict | None = None,
                 tag: str = "") -> LLMResponse:
        path = self.cache_dir / f"{self._key(system, user, json_schema)}.json"
        if path.exists():
            d = json.loads(path.read_text())
            return LLMResponse(d["text"], d["prompt_tokens"], d["completion_tokens"],
                               d["model"], cached=True)
        if self.mode == "replay":
            raise LLMError(f"replay miss for tag {tag!r} ({path.name})")
        resp = self.inner.complete(system, user, json_schema=json_schema, tag=tag)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"tag": tag, "text": resp.text, "model": resp.model,
                                    "prompt_tokens": resp.prompt_tokens,
                                    "completion_tokens": resp.completion_tokens}, indent=2))
        return resp
