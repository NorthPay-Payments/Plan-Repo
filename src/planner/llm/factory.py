"""Pick the LLM from environment: PLANNER_LLM = mock | ollama | replay (default: mock)."""
from __future__ import annotations

import os

from planner.llm.base import LLMClient
from planner.llm.mock import MockLLM
from planner.llm.ollama import OllamaClient
from planner.llm.replay import RecordReplayLLM


def build_llm(kind: str | None = None, *, seed: int | None = None,
              temperature: float | None = None) -> LLMClient:
    kind = (kind or os.getenv("PLANNER_LLM", "mock")).lower()
    cache = os.getenv("PLANNER_LLM_CACHE", ".llm_cache")
    if kind == "mock":
        return MockLLM()
    if kind == "ollama":
        if os.getenv("PLANNER_LLM_RECORD", "1") == "1":
            return RecordReplayLLM(OllamaClient(seed=seed, temperature=temperature), cache,
                                   mode="record")
        return OllamaClient(seed=seed, temperature=temperature)
    if kind == "replay":
        model = os.getenv("PLANNER_OLLAMA_MODEL", "qwen2.5:7b")
        sampling = None
        if seed is not None or temperature is not None:
            sampling = {"temperature": float(temperature or 0), "seed": 7 if seed is None else seed}
        return RecordReplayLLM(None, cache, mode="replay", model=model, sampling=sampling)
    raise ValueError(f"unknown PLANNER_LLM {kind!r} (expected mock | ollama | replay)")
