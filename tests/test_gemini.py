import json

import httpx
import pytest

from planner.llm import LLMError
from planner.llm.dotenv import load_dotenv
from planner.llm.gemini import GeminiClient, inline_refs
from planner.plan_models import Plan

PLAN_JSON = json.dumps({"ticket_id": "NP-101"})


def _ok(text=PLAN_JSON, finish="STOP", thought=None):
    parts = ([{"text": thought, "thought": True}] if thought else []) + [{"text": text}]
    return {"candidates": [{"content": {"parts": parts}, "finishReason": finish}],
            "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 20,
                              "thoughtsTokenCount": 5}}


def _client(monkeypatch, replies, **kw):
    """replies: list of (status, json) returned in order; records each request."""
    sent = []

    def fake_post(url, json, headers, timeout):
        sent.append({"url": url, "json": json, "headers": headers})
        status, body = replies[min(len(sent), len(replies)) - 1]
        return httpx.Response(status, json=body, request=httpx.Request("POST", url))
    monkeypatch.setattr(httpx, "post", fake_post)
    waits = []
    c = GeminiClient(api_key="test-key", sleep=waits.append, **kw)
    return c, sent, waits


def test_request_shape_and_parsing(monkeypatch):
    c, sent, _ = _client(monkeypatch, [(200, _ok(thought="hidden reasoning"))],
                         seed=3, temperature=0.7)
    r = c.complete("SYS", "USER", json_schema=Plan.model_json_schema())
    req = sent[0]
    assert req["url"].endswith(f"/v1beta/models/{c.model}:generateContent")
    assert req["headers"]["x-goog-api-key"] == "test-key" and "key=" not in req["url"]
    gen = req["json"]["generationConfig"]
    assert gen["seed"] == 3 and gen["temperature"] == 0.7
    assert gen["responseMimeType"] == "application/json"
    assert "$ref" not in json.dumps(gen["responseJsonSchema"])
    assert req["json"]["systemInstruction"]["parts"][0]["text"] == "SYS"
    assert r.text == PLAN_JSON  # thought parts are dropped
    assert r.prompt_tokens == 100 and r.completion_tokens == 25


def test_rate_limit_is_retried_with_server_delay(monkeypatch):
    limited = {"error": {"code": 429, "message": "quota",
                         "details": [{"retryDelay": "12s"}]}}
    c, sent, waits = _client(monkeypatch, [(429, limited), (200, _ok())])
    assert c.complete("s", "u").text == PLAN_JSON
    assert len(sent) == 2 and waits == [12.0]


def test_persistent_errors_raise_without_leaking_key(monkeypatch):
    c, _, _ = _client(monkeypatch, [(403, {"error": {"message": "API key not valid"}})])
    with pytest.raises(LLMError) as e:
        c.complete("s", "u")
    assert "403" in str(e.value) and "test-key" not in str(e.value)


def test_schema_rejection_falls_back_to_plain_json_for_that_schema_only(monkeypatch):
    from planner.plan_models import TicketAnalysis
    bad = {"error": {"message": "Invalid JSON payload: unsupported schema keyword"}}
    c, sent, _ = _client(monkeypatch, [(400, bad), (200, _ok()), (200, _ok()), (200, _ok())])
    assert c.complete("s", "u", json_schema=Plan.model_json_schema()).text == PLAN_JSON
    assert "responseJsonSchema" not in sent[1]["json"]["generationConfig"]
    c.complete("s", "u", json_schema=TicketAnalysis.model_json_schema())
    assert "responseJsonSchema" in sent[2]["json"]["generationConfig"]  # other schema unaffected
    c.complete("s", "u", json_schema=Plan.model_json_schema())
    assert "responseJsonSchema" not in sent[3]["json"]["generationConfig"]


def test_simplified_schema_keeps_shape_but_drops_heavy_rules():
    """Real 400 from Gemini on the full Plan schema: 'too many states for serving'."""
    from planner.llm.gemini import simplify_schema
    out = simplify_schema(Plan.model_json_schema())
    text = json.dumps(out)
    for kw in ('"maxItems"', '"minItems"', '"maxLength"', '"pattern"', '"$ref"'):
        assert kw not in text
    epic = out["properties"]["epics"]["items"]
    assert "title" in epic["properties"] and "title" in epic["required"]  # field names kept
    story = epic["properties"]["stories"]["items"]
    assert "covers" in story["required"]


@pytest.mark.parametrize("finish, msg", [("MAX_TOKENS", "token cap"), ("SAFETY", "SAFETY")])
def test_bad_finish_reasons_raise(monkeypatch, finish, msg):
    c, _, _ = _client(monkeypatch, [(200, _ok(finish=finish))])
    with pytest.raises(LLMError, match=msg):
        c.complete("s", "u")


def test_missing_key_is_a_clear_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(LLMError, match="GEMINI_API_KEY"):
        GeminiClient()


def test_inline_refs_resolves_nested_defs():
    out = inline_refs(Plan.model_json_schema())
    assert "$defs" not in out and "$ref" not in json.dumps(out)
    story = out["properties"]["epics"]["items"]["properties"]["stories"]["items"]
    assert "covers" in story["required"]


def test_dotenv_loads_without_overriding_env(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text('# comment\nexport GEMINI_API_KEY="abc"\nPLANNER_X=1\n')
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("PLANNER_X", "keep")
    load_dotenv([env])
    import os
    assert os.environ["GEMINI_API_KEY"] == "abc" and os.environ["PLANNER_X"] == "keep"
    monkeypatch.delenv("GEMINI_API_KEY")
