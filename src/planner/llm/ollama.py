"""Ollama (local model) client. No account, no cost, no rate limits."""
from __future__ import annotations

import os

import httpx

from planner.llm.base import LLMError, LLMResponse


class OllamaClient:
    def __init__(self, model: str | None = None, host: str | None = None, timeout: float = 600,
                 *, seed: int | None = None, temperature: float | None = None):
        self.seed = seed if seed is not None else int(os.getenv("PLANNER_OLLAMA_SEED", "7"))
        self.temperature = (temperature if temperature is not None
                            else float(os.getenv("PLANNER_OLLAMA_TEMPERATURE", "0")))
        self.model = model or os.getenv("PLANNER_OLLAMA_MODEL", "qwen2.5:7b")
        self.host = (host or os.getenv("OLLAMA_HOST", "http://localhost:11434")).rstrip("/")
        self.timeout = timeout
        self.max_output_tokens = int(os.getenv("PLANNER_OLLAMA_MAX_TOKENS", "4096"))

    def complete(self, system: str, user: str, *, json_schema: dict | None = None,
                 tag: str = "") -> LLMResponse:
        payload = {
            "model": self.model,
            "stream": False,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
            "format": json_schema or "json",
            # 8k context fits our ~3-4k token prompts with room for the reply; keep_alive keeps
            # the model loaded between tickets so an eval run does not pay load time per call.
            "options": {"temperature": self.temperature, "seed": self.seed, "num_ctx": 8192,
                        "num_predict": self.max_output_tokens},
            "keep_alive": "30m",
        }
        try:
            r = httpx.post(f"{self.host}/api/chat", json=payload, timeout=self.timeout)
            r.raise_for_status()
        except httpx.HTTPError as e:
            raise LLMError(f"Ollama request failed ({self.host}, model {self.model}): {e}") from e
        data = r.json()
        if data.get("done_reason") == "length":
            raise LLMError(f"model output hit the {self.max_output_tokens}-token cap "
                           "(runaway generation); reply discarded")
        return LLMResponse(
            text=data.get("message", {}).get("content", ""),
            prompt_tokens=data.get("prompt_eval_count", 0),
            completion_tokens=data.get("eval_count", 0),
            model=self.model,
        )

    @property
    def sampling(self) -> dict:
        return {"temperature": self.temperature, "seed": self.seed}
