"""Anthropic / Gemini / Ollama clients exercised against fake HTTP transports
(no network or API keys), plus structured-output helpers and the registry."""
import json

import httpx
import pytest

from app.ai import registry
from app.ai.anthropic_provider import AnthropicLLMProvider
from app.ai.base import LLMProvider, Message, ProviderError
from app.ai.gemini_provider import GeminiEmbeddingProvider, GeminiLLMProvider
from app.ai.ollama_provider import OllamaEmbeddingProvider, OllamaLLMProvider
from app.ai.structured import complete_json, extract_json
from app.config import settings

MSGS = [Message("system", "be brief"), Message("user", "hi"), Message("user", "there")]


def _sse(events: list[dict]) -> str:
    return "".join(f"data: {json.dumps(e)}\n\n" for e in events)


# ----------------------------------------------------------------- Anthropic
def test_anthropic_complete_and_stream(monkeypatch):
    monkeypatch.setattr(settings, "ANTHROPIC_API_KEY", "sk-ant-test")
    seen = []

    def handler(req: httpx.Request) -> httpx.Response:
        assert req.url.path == "/v1/messages"
        assert req.headers["x-api-key"] == "sk-ant-test"
        assert req.headers["anthropic-version"] == settings.ANTHROPIC_VERSION
        body = json.loads(req.content)
        seen.append(body)
        assert body["system"] == "be brief"  # system prompt is a top-level field
        assert body["messages"] == [{"role": "user", "content": "hi\n\nthere"}]  # consecutive turns merged
        assert body["max_tokens"] > 0
        if body["stream"]:
            return httpx.Response(200, text=_sse([
                {"type": "message_start", "message": {}},
                {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Hel"}},
                {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "lo"}},
                {"type": "message_stop"},
            ]), headers={"content-type": "text/event-stream"})
        return httpx.Response(200, json={"content": [{"type": "text", "text": "Hello"}]})

    llm = AnthropicLLMProvider(transport=httpx.MockTransport(handler))
    assert llm.complete(MSGS, max_tokens=50) == "Hello"
    assert seen[0]["max_tokens"] == 50
    assert "".join(llm.stream(MSGS)) == "Hello"


def test_anthropic_auth_error_is_readable(monkeypatch):
    monkeypatch.setattr(settings, "ANTHROPIC_API_KEY", "sk-ant-SECRET123")
    t = httpx.MockTransport(lambda r: httpx.Response(401, json={"error": {"message": "invalid x-api-key"}}))
    with pytest.raises(ProviderError) as e:
        AnthropicLLMProvider(transport=t).complete(MSGS)
    assert "401" in str(e.value) and "SECRET123" not in str(e.value)


# -------------------------------------------------------------------- Gemini
def test_gemini_complete_stream_and_embed(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "g-test")
    monkeypatch.setattr(settings, "EMBEDDING_DIM", 3)

    def handler(req: httpx.Request) -> httpx.Response:
        assert req.headers["x-goog-api-key"] == "g-test"
        body = json.loads(req.content)
        path = req.url.path
        if path.endswith(":batchEmbedContents"):
            assert all(r["outputDimensionality"] == 3 for r in body["requests"])
            return httpx.Response(200, json={"embeddings": [{"values": [1.0, 0.0, 0.0]} for _ in body["requests"]]})
        assert body["systemInstruction"] == {"parts": [{"text": "be brief"}]}
        assert body["contents"] == [{"role": "user", "parts": [{"text": "hi\n\nthere"}]}]
        if path.endswith(":streamGenerateContent"):
            assert req.url.params["alt"] == "sse"
            chunk = lambda t: {"candidates": [{"content": {"parts": [{"text": t}]}}]}  # noqa: E731
            return httpx.Response(200, text=_sse([chunk("Hi "), chunk("you")]))
        assert path.endswith(f"/models/{settings.GEMINI_MODEL}:generateContent")
        assert body["generationConfig"]["responseMimeType"] == "application/json"
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}]})

    t = httpx.MockTransport(handler)
    llm = GeminiLLMProvider(transport=t)
    assert llm.complete(MSGS, json_mode=True) == '{"ok": true}'
    assert "".join(llm.stream(MSGS)) == "Hi you"
    emb = GeminiEmbeddingProvider(transport=t)
    assert emb.embed(["a", "b", "c"]) == [[1.0, 0.0, 0.0]] * 3


def test_gemini_blocked_prompt(monkeypatch):
    t = httpx.MockTransport(lambda r: httpx.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}}))
    with pytest.raises(ProviderError, match="SAFETY"):
        GeminiLLMProvider(transport=t).complete(MSGS)


# -------------------------------------------------------------------- Ollama
def test_ollama_complete_stream_and_embed():
    def handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content)
        if req.url.path == "/api/embed":
            return httpx.Response(200, json={"embeddings": [[0.5, 0.5] for _ in body["input"]]})
        assert req.url.path == "/api/chat"
        assert body["messages"][0] == {"role": "system", "content": "be brief"}
        if body["stream"]:
            lines = [{"message": {"content": "Hel"}, "done": False}, {"message": {"content": "lo"}, "done": True}]
            return httpx.Response(200, text="\n".join(json.dumps(x) for x in lines) + "\n")
        assert body.get("format") == "json"
        return httpx.Response(200, json={"message": {"content": "{}"}, "done": True})

    t = httpx.MockTransport(handler)
    llm = OllamaLLMProvider(transport=t)
    assert llm.complete(MSGS, json_mode=True) == "{}"
    assert "".join(llm.stream(MSGS)) == "Hello"
    assert OllamaEmbeddingProvider(transport=t).embed(["x", "y"]) == [[0.5, 0.5]] * 2


def test_connection_errors_become_provider_errors():
    def boom(req):
        raise httpx.ConnectError("refused")

    with pytest.raises(ProviderError, match="connection failed"):
        OllamaLLMProvider(transport=httpx.MockTransport(boom)).complete(MSGS)
    with pytest.raises(ProviderError):
        list(OllamaLLMProvider(transport=httpx.MockTransport(boom)).stream(MSGS))


# ------------------------------------------------------- structured output
def test_extract_json_variants():
    assert extract_json('{"a": 1}') == {"a": 1}
    assert extract_json('Sure!\n```json\n{"a": 2}\n```') == {"a": 2}
    assert extract_json('Here you go: {"a": 3} hope it helps') == {"a": 3}
    with pytest.raises(ValueError):
        extract_json("no json here")


class ScriptedLLM(LLMProvider):
    name, model, generative = "fake", "fake-1", True

    def __init__(self, outputs):
        self.outputs, self.calls = list(outputs), []

    def complete(self, messages, **kw):
        self.calls.append(messages)
        out = self.outputs.pop(0)
        if isinstance(out, Exception):
            raise out
        return out

    def stream(self, messages, **kw):
        yield self.complete(messages)


def _need_x(d):
    if "x" not in d:
        raise ValueError("missing x")
    return d["x"]


def test_complete_json_retries_with_feedback():
    llm = ScriptedLLM(["not json", '{"x": 42}'])
    assert complete_json(llm, "sys", "user", _need_x) == 42
    assert len(llm.calls) == 2
    assert "invalid" in llm.calls[1][-1].content  # validation error fed back to the model


def test_complete_json_gives_up_and_handles_errors():
    assert complete_json(ScriptedLLM(['{"y": 1}', '{"y": 2}']), "s", "u", _need_x) is None
    assert complete_json(ScriptedLLM([ProviderError("quota")]), "s", "u", _need_x) is None
    assert complete_json(registry.build_llm("mock"), "s", "u", _need_x) is None  # mock is not generative


# ------------------------------------------------------------------ registry
@pytest.mark.parametrize("provider", ["openai", "anthropic", "gemini"])
def test_registry_requires_keys(monkeypatch, provider):
    monkeypatch.setattr(settings, f"{provider.upper()}_API_KEY", "")
    with pytest.raises(ProviderError, match="_API_KEY is not set"):
        registry.build_llm(provider)


def test_registry_builds_each_provider(monkeypatch):
    for p in ("openai", "anthropic", "gemini"):
        monkeypatch.setattr(settings, f"{p.upper()}_API_KEY", "k")
    assert registry.build_llm("anthropic").name == "anthropic"
    assert registry.build_llm("gemini").model == settings.GEMINI_MODEL
    assert registry.build_llm("ollama").name == "ollama"  # no key needed
    assert registry.build_embedder("gemini").identity == f"gemini:{settings.GEMINI_EMBEDDING_MODEL}"
