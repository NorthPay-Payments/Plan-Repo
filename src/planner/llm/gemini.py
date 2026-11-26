"""Google Gemini API client (free tier works). Key from GEMINI_API_KEY, never logged.

Uses the REST endpoint directly (httpx), so no extra SDK is needed:
  POST {host}/v1beta/models/{model}:generateContent   header x-goog-api-key: <key>
"""
from __future__ import annotations

import copy
import json
import os
import re
import time
from collections.abc import Callable

import httpx

from planner.llm.base import LLMError, LLMResponse

DEFAULT_MODEL = "gemini-3.1-flash-lite"
DEFAULT_HOST = "https://generativelanguage.googleapis.com"
RETRY_STATUS = {429, 500, 502, 503, 504}


def inline_refs(schema: dict) -> dict:
    """Pydantic emits $defs/$ref; inline them so the schema is self-contained."""
    schema = copy.deepcopy(schema)
    defs = schema.pop("$defs", {})

    def walk(node, depth=0):
        if depth > 20:
            raise LLMError("schema nesting too deep to inline")
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str) and ref.startswith("#/$defs/"):
                target = copy.deepcopy(defs[ref.split("/")[-1]])
                extra = {k: v for k, v in node.items() if k != "$ref"}
                return walk({**target, **extra}, depth + 1)
            return {k: walk(v, depth) for k, v in node.items()}
        if isinstance(node, list):
            return [walk(v, depth) for v in node]
        return node

    return walk(schema)


# Gemini rejects our full Plan schema ("too many states for serving"): length limits, numeric
# bounds and regex patterns blow up its constrained decoder. We send it the shape only (fields,
# types, required, enums); Pydantic still enforces every limit on the reply.
_HEAVY_KEYWORDS = {"maxItems", "minItems", "maxLength", "minLength", "pattern", "minimum",
                   "maximum", "exclusiveMinimum", "exclusiveMaximum", "format"}


def simplify_schema(schema: dict) -> dict:
    """Inline refs and drop heavy keywords. Keys inside `properties` are field names, never
    keywords, so a field called e.g. `pattern` or `title` is kept."""
    def walk(node, in_properties=False):
        if isinstance(node, dict):
            if in_properties:
                return {k: walk(v) for k, v in node.items()}
            return {k: walk(v, in_properties=(k == "properties"))
                    for k, v in node.items() if k not in _HEAVY_KEYWORDS}
        if isinstance(node, list):
            return [walk(v) for v in node]
        return node
    return walk(inline_refs(schema))


class GeminiClient:
    def __init__(self, model: str | None = None, api_key: str | None = None,
                 host: str | None = None, timeout: float = 120, *,
                 seed: int | None = None, temperature: float | None = None,
                 max_retries: int = 4, sleep: Callable[[float], None] = time.sleep):
        self.model = model or os.getenv("PLANNER_GEMINI_MODEL", DEFAULT_MODEL)
        self._key = api_key or os.getenv("GEMINI_API_KEY", "")
        if not self._key:
            raise LLMError("GEMINI_API_KEY is not set (put it in .env or the environment)")
        self.host = (host or os.getenv("PLANNER_GEMINI_HOST", DEFAULT_HOST)).rstrip("/")
        self.timeout = timeout
        self.seed = seed if seed is not None else int(os.getenv("PLANNER_OLLAMA_SEED", "7"))
        self.temperature = (temperature if temperature is not None
                            else float(os.getenv("PLANNER_OLLAMA_TEMPERATURE", "0")))
        # Thinking models spend output tokens on reasoning too, so leave generous room.
        self.max_output_tokens = int(os.getenv("PLANNER_GEMINI_MAX_TOKENS", "16384"))
        self.max_retries = max_retries
        self._sleep = sleep
        self._rejected_schemas: set[str] = set()

    @property
    def sampling(self) -> dict:
        return {"temperature": self.temperature, "seed": self.seed}

    def _body(self, system: str, user: str, json_schema: dict | None) -> dict:
        gen = {"temperature": self.temperature, "seed": self.seed,
               "maxOutputTokens": self.max_output_tokens,
               "responseMimeType": "application/json"}
        if json_schema and _schema_key(json_schema) not in self._rejected_schemas:
            gen["responseJsonSchema"] = simplify_schema(json_schema)
        return {"systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": gen}

    def _post(self, body: dict) -> httpx.Response:
        url = f"{self.host}/v1beta/models/{self.model}:generateContent"
        headers = {"x-goog-api-key": self._key, "content-type": "application/json"}
        delay = 2.0
        for attempt in range(self.max_retries + 1):
            try:
                r = httpx.post(url, json=body, headers=headers, timeout=self.timeout)
            except httpx.HTTPError as e:
                if attempt == self.max_retries:
                    raise LLMError(f"Gemini request failed (model {self.model}): "
                                   f"{type(e).__name__}") from e
                self._sleep(delay)
                delay *= 2
                continue
            if r.status_code in RETRY_STATUS and attempt < self.max_retries:
                self._sleep(_retry_after(r) or delay)
                delay *= 2
                continue
            return r
        raise LLMError("unreachable")  # pragma: no cover

    def complete(self, system: str, user: str, *, json_schema: dict | None = None,
                 tag: str = "") -> LLMResponse:
        r = self._post(self._body(system, user, json_schema))
        if (r.status_code == 400 and json_schema and "schema" in r.text.lower()
                and _schema_key(json_schema) not in self._rejected_schemas):
            # The API rejected this schema; use plain JSON mode for it (other schemas keep
            # structured output). Pydantic validation still checks every reply.
            self._rejected_schemas.add(_schema_key(json_schema))
            r = self._post(self._body(system, user, json_schema))
        if r.status_code != 200:
            raise LLMError(f"Gemini HTTP {r.status_code} (model {self.model}): "
                           f"{_error_message(r)}")
        data = r.json()
        block = data.get("promptFeedback", {}).get("blockReason")
        if block:
            raise LLMError(f"Gemini blocked the prompt: {block}")
        cands = data.get("candidates") or []
        if not cands:
            raise LLMError("Gemini returned no candidates")
        cand = cands[0]
        reason = cand.get("finishReason", "STOP")
        if reason == "MAX_TOKENS":
            raise LLMError(f"model output hit the {self.max_output_tokens}-token cap "
                           "(runaway generation); reply discarded")
        if reason not in {"STOP", "FINISH_REASON_UNSPECIFIED"}:
            raise LLMError(f"Gemini stopped early: {reason}")
        parts = cand.get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        usage = data.get("usageMetadata", {})
        return LLMResponse(
            text=text,
            prompt_tokens=usage.get("promptTokenCount", 0),
            completion_tokens=(usage.get("candidatesTokenCount", 0)
                               + usage.get("thoughtsTokenCount", 0)),
            model=self.model,
        )


def _schema_key(schema: dict) -> str:
    return json.dumps(schema, sort_keys=True)


def _retry_after(r: httpx.Response) -> float | None:
    """Honour the server's suggested wait (Retry-After header or RetryInfo '30s')."""
    if r.headers.get("retry-after", "").isdigit():
        return min(float(r.headers["retry-after"]), 90.0)
    m = re.search(r'"retryDelay":\s*"(\d+(?:\.\d+)?)s"', r.text)
    return min(float(m.group(1)), 90.0) if m else None


def _error_message(r: httpx.Response) -> str:
    try:
        return str(r.json().get("error", {}).get("message", ""))[:300]
    except ValueError:
        return r.text[:300]
