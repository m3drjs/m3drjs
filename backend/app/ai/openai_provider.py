"""OpenAI-compatible provider (chat + embeddings) using httpx.

Works with OpenAI and any OpenAI-compatible API (Groq, Together, OpenRouter,
vLLM, LM Studio, Ollama's /v1 endpoint, ...) via ``OPENAI_BASE_URL``.
"""
from __future__ import annotations

import json
from collections.abc import Iterator

import httpx

from app.ai.base import EmbeddingProvider, LLMProvider, Message, ProviderError, http_call, raise_for_status
from app.config import settings


def iter_sse_data(resp: httpx.Response) -> Iterator[str]:
    """Yield the payload of each ``data:`` line of a Server-Sent Events stream."""
    for line in resp.iter_lines():
        if line.startswith("data:"):
            yield line[5:].strip()


class OpenAILLMProvider(LLMProvider):
    name = "openai"

    def __init__(self, transport: httpx.BaseTransport | None = None):
        self.model = settings.OPENAI_MODEL
        self._base = settings.OPENAI_BASE_URL.rstrip("/")
        self._key = settings.OPENAI_API_KEY
        self._transport = transport

    def _client(self) -> httpx.Client:
        return httpx.Client(timeout=settings.AI_TIMEOUT_SECONDS, transport=self._transport)

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"}

    def _payload(self, messages: list[Message], temperature: float, stream: bool) -> dict:
        return {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "stream": stream,
        }

    def complete(self, messages, *, temperature=0.7, json_mode=False, max_tokens=None) -> str:
        payload = self._payload(messages, temperature, False)
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        if max_tokens:
            payload["max_tokens"] = max_tokens

        def call():
            with self._client() as client:
                resp = client.post(f"{self._base}/chat/completions", headers=self._headers(), json=payload)
                raise_for_status(self.name, resp)
                data = resp.json()
            try:
                return data["choices"][0]["message"]["content"] or ""
            except (KeyError, IndexError, TypeError) as e:
                raise ProviderError(f"{self.name}: unexpected response shape") from e

        return http_call(self.name, call)

    def stream(self, messages, *, temperature=0.7) -> Iterator[str]:
        payload = self._payload(messages, temperature, True)
        try:
            with self._client() as client:
                with client.stream("POST", f"{self._base}/chat/completions", headers=self._headers(), json=payload) as resp:
                    raise_for_status(self.name, resp)
                    for data in iter_sse_data(resp):
                        if data == "[DONE]":
                            break
                        try:
                            delta = json.loads(data)["choices"][0]["delta"].get("content") or ""
                        except (ValueError, KeyError, IndexError, TypeError):
                            continue
                        if delta:
                            yield delta
        except httpx.HTTPError as e:
            raise ProviderError(f"{self.name} connection failed: {e}") from e


class OpenAIEmbeddingProvider(EmbeddingProvider):
    name = "openai"
    batch_size = 128

    def __init__(self, transport: httpx.BaseTransport | None = None):
        self.model = settings.OPENAI_EMBEDDING_MODEL
        self._base = settings.OPENAI_BASE_URL.rstrip("/")
        self._key = settings.OPENAI_API_KEY
        self.dim = settings.EMBEDDING_DIM
        self._transport = transport

    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        payload: dict = {"model": self.model, "input": texts}
        if "text-embedding-3" in self.model:
            payload["dimensions"] = self.dim  # keep vectors consistent with EMBEDDING_DIM
        headers = {"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"}

        def call():
            with httpx.Client(timeout=settings.AI_TIMEOUT_SECONDS, transport=self._transport) as client:
                resp = client.post(f"{self._base}/embeddings", headers=headers, json=payload)
                raise_for_status(self.name, resp)
                data = resp.json()["data"]
            return [item["embedding"] for item in sorted(data, key=lambda d: d.get("index", 0))]

        return http_call(self.name, call)
