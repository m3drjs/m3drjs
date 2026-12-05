"""Ollama provider (native API): fully local, private chat + embeddings.

    ollama pull llama3.2 && ollama pull nomic-embed-text
"""
from __future__ import annotations

import json
from collections.abc import Iterator

import httpx

from app.ai.base import EmbeddingProvider, LLMProvider, ProviderError, http_call, raise_for_status
from app.config import settings


class OllamaLLMProvider(LLMProvider):
    name = "ollama"

    def __init__(self, transport: httpx.BaseTransport | None = None):
        self.model = settings.OLLAMA_MODEL
        self._base = settings.OLLAMA_BASE_URL.rstrip("/")
        self._transport = transport

    def _payload(self, messages, temperature: float, stream: bool, json_mode: bool = False, max_tokens=None) -> dict:
        options: dict = {"temperature": temperature}
        if max_tokens:
            options["num_predict"] = max_tokens
        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": stream,
            "options": options,
        }
        if json_mode:
            payload["format"] = "json"
        return payload

    def complete(self, messages, *, temperature=0.7, json_mode=False, max_tokens=None) -> str:
        payload = self._payload(messages, temperature, False, json_mode, max_tokens)

        def call():
            with httpx.Client(timeout=settings.AI_TIMEOUT_SECONDS, transport=self._transport) as client:
                resp = client.post(f"{self._base}/api/chat", json=payload)
                raise_for_status(self.name, resp)
                return (resp.json().get("message") or {}).get("content", "")

        return http_call(self.name, call)

    def stream(self, messages, *, temperature=0.7) -> Iterator[str]:
        payload = self._payload(messages, temperature, True)
        try:
            with httpx.Client(timeout=settings.AI_TIMEOUT_SECONDS, transport=self._transport) as client:
                with client.stream("POST", f"{self._base}/api/chat", json=payload) as resp:
                    raise_for_status(self.name, resp)
                    for line in resp.iter_lines():  # newline-delimited JSON
                        if not line.strip():
                            continue
                        try:
                            event = json.loads(line)
                        except ValueError:
                            continue
                        if event.get("error"):
                            raise ProviderError(f"{self.name}: {event['error']}")
                        text = (event.get("message") or {}).get("content", "")
                        if text:
                            yield text
                        if event.get("done"):
                            break
        except httpx.HTTPError as e:
            raise ProviderError(f"{self.name} connection failed (is `ollama serve` running?): {e}") from e


class OllamaEmbeddingProvider(EmbeddingProvider):
    name = "ollama"
    batch_size = 64

    def __init__(self, transport: httpx.BaseTransport | None = None):
        self.model = settings.OLLAMA_EMBEDDING_MODEL
        self._base = settings.OLLAMA_BASE_URL.rstrip("/")
        self.dim = settings.EMBEDDING_DIM  # informational; the model decides the real size
        self._transport = transport

    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        def call():
            with httpx.Client(timeout=settings.AI_TIMEOUT_SECONDS, transport=self._transport) as client:
                resp = client.post(f"{self._base}/api/embed", json={"model": self.model, "input": texts})
                raise_for_status(self.name, resp)
                return resp.json()["embeddings"]

        return http_call(self.name, call)
