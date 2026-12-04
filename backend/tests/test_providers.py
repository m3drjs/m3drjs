"""Provider tests — the OpenAI-compatible client is exercised with a fake
HTTP transport, so no network or API key is needed."""
import json

import httpx

from app.ai.base import Message
from app.ai.mock import MockEmbeddingProvider, MockLLMProvider
from app.ai.openai_provider import OpenAIEmbeddingProvider, OpenAILLMProvider
from app.services.vector_store import cosine_similarity


def _handler(request: httpx.Request) -> httpx.Response:
    assert request.headers["Authorization"].startswith("Bearer ")
    body = json.loads(request.content)
    if request.url.path.endswith("/embeddings"):
        return httpx.Response(200, json={"data": [{"embedding": [0.1, 0.2, 0.3]} for _ in body["input"]]})
    if body.get("stream"):
        sse = "".join(
            f"data: {json.dumps({'choices': [{'delta': {'content': t}}]})}\n\n" for t in ["Hel", "lo", "!"]
        ) + "data: [DONE]\n\n"
        return httpx.Response(200, text=sse, headers={"content-type": "text/event-stream"})
    assert body["messages"][-1] == {"role": "user", "content": "hi"}
    return httpx.Response(200, json={"choices": [{"message": {"content": "Hello!"}}]})


def test_openai_complete_stream_and_embed():
    t = httpx.MockTransport(_handler)
    llm = OpenAILLMProvider(transport=t)
    msgs = [Message("system", "be nice"), Message("user", "hi")]
    assert llm.complete(msgs) == "Hello!"
    assert "".join(llm.stream(msgs)) == "Hello!"
    assert OpenAIEmbeddingProvider(transport=t).embed(["a", "b"]) == [[0.1, 0.2, 0.3]] * 2


def test_mock_embeddings_are_semantic():
    e = MockEmbeddingProvider(dim=384)
    a, b, c = e.embed(["neural network training", "training neural networks", "chocolate cake recipe"])
    assert abs(sum(x * x for x in a) - 1) < 1e-6  # unit length
    assert cosine_similarity(a, b) > cosine_similarity(a, c)


def test_mock_llm_rag_uses_context():
    llm = MockLLMProvider()
    out = llm.complete([
        Message("system", "CONTEXT:\nThe Eiffel Tower is located in Paris, France.\nBananas are yellow fruits rich in potassium."),
        Message("user", "Where is the Eiffel Tower located?"),
    ])
    assert "Paris" in out and "Bananas" not in out
