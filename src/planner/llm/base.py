"""Provider-neutral LLM interface. Every client returns JSON text plus token counts."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class LLMError(Exception):
    pass


@dataclass
class LLMResponse:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    model: str = ""
    cached: bool = False

    @property
    def tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


class LLMClient(Protocol):
    model: str

    def complete(self, system: str, user: str, *, json_schema: dict | None = None,
                 tag: str = "") -> LLMResponse:
        """Return the model's reply. `tag` (e.g. 'plan:NP-101') is used by mocks only."""
        ...
