"""Pick the LLM from environment: PLANNER_LLM = mock | ollama | gemini | replay (default mock)."""
from __future__ import annotations

import os

from planner.llm.base import LLMClient
from planner.llm.dotenv import load_dotenv
from planner.llm.gemini import GeminiClient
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
    if kind == "gemini":
        load_dotenv()
        client = GeminiClient(seed=seed, temperature=temperature)
        if os.getenv("PLANNER_LLM_RECORD", "1") == "1":
            return RecordReplayLLM(client, cache, mode="record")
        return client
    if kind == "replay":
        # Which recorded model to replay: PLANNER_REPLAY_MODEL (e.g. gemini-3.1-flash-lite),
        # else the Ollama model.
        model = os.getenv("PLANNER_REPLAY_MODEL") or os.getenv("PLANNER_OLLAMA_MODEL",
                                                               "qwen2.5:7b")
        sampling = None
        if seed is not None or temperature is not None:
            sampling = {"temperature": float(temperature or 0), "seed": 7 if seed is None else seed}
        return RecordReplayLLM(None, cache, mode="replay", model=model, sampling=sampling)
    raise ValueError(f"unknown PLANNER_LLM {kind!r} (expected mock | ollama | gemini | replay)")


FALLBACK_TEMPERATURE = 0.7
FALLBACK_SEED_OFFSET = 1000


def build_fallback_llm(kind: str | None = None, *, seed: int | None = None) -> LLMClient | None:
    """The one fresh-seed retry used when a plan fails validation after all repairs.

    Same model, temperature 0.7, seed = main seed + 1000 so it never repeats the main sample.
    None for the mock LLM (its replies are scripted) or when PLANNER_FALLBACK=0.
    """
    kind = (kind or os.getenv("PLANNER_LLM", "mock")).lower()
    if kind == "mock" or os.getenv("PLANNER_FALLBACK", "1") != "1":
        return None
    base = seed if seed is not None else int(os.getenv("PLANNER_OLLAMA_SEED", "7"))
    return build_llm(kind, seed=base + FALLBACK_SEED_OFFSET, temperature=FALLBACK_TEMPERATURE)
