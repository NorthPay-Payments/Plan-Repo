import httpx
import pytest

from planner.llm import LLMError, build_llm
from planner.llm.base import LLMResponse
from planner.llm.mock import MockLLM
from planner.llm.ollama import OllamaClient
from planner.llm.replay import RecordReplayLLM


class Counting:
    model = "fake"

    def __init__(self):
        self.n = 0

    def complete(self, system, user, *, json_schema=None, tag=""):
        self.n += 1
        return LLMResponse("{}", 10, 5, self.model)


def test_record_then_replay(tmp_path):
    inner = Counting()
    rec = RecordReplayLLM(inner, tmp_path)
    rec.complete("s", "u")
    assert rec.complete("s", "u").cached and inner.n == 1
    rep = RecordReplayLLM(None, tmp_path, mode="replay", model="fake")
    assert rep.complete("s", "u").text == "{}"
    with pytest.raises(LLMError):
        rep.complete("s", "different prompt")


def test_mock_sequences_and_missing_tag():
    m = MockLLM({"a": ["1", "2"]}, fixtures_dir=None)
    assert [m.complete("", "", tag="a").text for _ in range(3)] == ["1", "2", "2"]
    with pytest.raises(LLMError):
        m.complete("", "", tag="b")


def test_factory(monkeypatch):
    assert isinstance(build_llm("mock"), MockLLM)
    with pytest.raises(ValueError):
        build_llm("gpt")


def test_ollama_client_parses_response(monkeypatch):
    def fake_post(url, json, timeout):
        assert url.endswith("/api/chat") and json["options"]["temperature"] == 0
        assert json["keep_alive"] == "30m" and json["options"]["num_ctx"] == 8192
        return httpx.Response(200, json={"message": {"content": "{}"}, "prompt_eval_count": 7,
                                         "eval_count": 3}, request=httpx.Request("POST", url))
    monkeypatch.setattr(httpx, "post", fake_post)
    r = OllamaClient(model="m").complete("s", "u")
    assert r.text == "{}" and r.tokens == 10


def test_ollama_down_raises_llm_error(monkeypatch):
    def boom(*a, **k):
        raise httpx.ConnectError("refused")
    monkeypatch.setattr(httpx, "post", boom)
    with pytest.raises(LLMError, match="Ollama request failed"):
        OllamaClient(model="m").complete("s", "u")


def test_ollama_runaway_output_raises(monkeypatch):
    def fake_post(url, json, timeout):
        assert json["options"]["num_predict"] == 4096
        return httpx.Response(200, json={"message": {"content": "[\"S1.1.1\", "},
                                         "done_reason": "length"},
                              request=httpx.Request("POST", url))
    monkeypatch.setattr(httpx, "post", fake_post)
    with pytest.raises(LLMError, match="token cap"):
        OllamaClient(model="m").complete("s", "u")


def test_ollama_sends_configured_seed_and_temperature(monkeypatch):
    seen = {}

    def fake_post(url, json, timeout):
        seen.update(json["options"])
        return httpx.Response(200, json={"message": {"content": "{}"}},
                              request=httpx.Request("POST", url))
    monkeypatch.setattr(httpx, "post", fake_post)
    OllamaClient(seed=3, temperature=0.7).complete("s", "u")
    assert seen["seed"] == 3 and seen["temperature"] == 0.7


def test_default_sampling_is_greedy_seed_7(monkeypatch):
    monkeypatch.delenv("PLANNER_OLLAMA_SEED", raising=False)
    monkeypatch.delenv("PLANNER_OLLAMA_TEMPERATURE", raising=False)
    assert OllamaClient().sampling == {"temperature": 0.0, "seed": 7}


class _Sampler:
    model = "m"

    def __init__(self, seed, temperature=0.7):
        self.sampling = {"temperature": temperature, "seed": seed}
        self.calls = 0

    def complete(self, system, user, *, json_schema=None, tag=""):
        self.calls += 1
        return LLMResponse(f"seed{self.sampling['seed']}", 1, 1, "m")


def test_cache_key_separates_seeds_but_keeps_default_recordings(tmp_path):
    a, b = _Sampler(1), _Sampler(2)
    RecordReplayLLM(a, tmp_path).complete("s", "u")
    assert RecordReplayLLM(b, tmp_path).complete("s", "u").text == "seed2"  # no cross-seed hit
    default = RecordReplayLLM(_Sampler(7, 0.0), tmp_path)
    legacy = RecordReplayLLM(None, tmp_path, mode="replay", model="m")
    assert default._key("s", "u", None) == legacy._key("s", "u", None)


def test_fallback_llm_uses_fresh_seed_and_sampling(monkeypatch, tmp_path):
    from planner.llm import build_fallback_llm
    monkeypatch.setenv("PLANNER_LLM_CACHE", str(tmp_path))
    assert build_fallback_llm("mock") is None
    fb = build_fallback_llm("ollama", seed=3)
    assert fb.sampling == {"temperature": 0.7, "seed": 1003}
    monkeypatch.setenv("PLANNER_FALLBACK", "0")
    assert build_fallback_llm("ollama") is None
