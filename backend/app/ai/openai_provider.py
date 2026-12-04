"""OpenAI-compatible provider (chat + embeddings) using httpx."""
from __future__ import annotations

import json
from collections.abc import Iterator

import httpx

from app.ai.base import EmbeddingProvider, LLMProvider, Message
from app.config import settings


def _to_dicts(messages: list[Message]) -> list[dict]:
    return [{"role": m.role, "content": m.content} for m in messages]


class OpenAILLMProvider(LLMProvider):
    """Works with OpenAI and any OpenAI-compatible API (Groq, Together, Ollama, vLLM, LM Studio...)."""

    name = "openai"

    def __init__(self, transport: httpx.BaseTransport | None = None):
        self.model = settings.OPENAI_MODEL
        self._base = settings.OPENAI_BASE_URL.rstrip("/")
        self._key = settings.OPENAI_API_KEY
        self._transport = transport

    def _client(self) -> httpx.Client:
        return httpx.Client(timeout=60, transport=self._transport)

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self._key}",
            "Content-Type": "application/json",
        }

    def complete(self, messages: list[Message], **kwargs) -> str:
        payload = {
            "model": self.model,
            "messages": _to_dicts(messages),
            "temperature": kwargs.get("temperature", 0.7),
            "stream": False,
        }
        with self._client() as client:
            resp = client.post(
                f"{self._base}/chat/completions", headers=self._headers(), json=payload
            )
            resp.raise_for_status()
            data = resp.json()
        return data["choices"][0]["message"]["content"]

    def stream(self, messages: list[Message], **kwargs) -> Iterator[str]:
        payload = {
            "model": self.model,
            "messages": _to_dicts(messages),
            "temperature": kwargs.get("temperature", 0.7),
            "stream": True,
        }
        with self._client() as client:
            with client.stream(
                "POST",
                f"{self._base}/chat/completions",
                headers=self._headers(),
                json=payload,
            ) as resp:
                resp.raise_for_status()
                for line in resp.iter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    data = line[len("data:") :].strip()
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        delta = chunk["choices"][0]["delta"].get("content") or ""
                    except (ValueError, KeyError, IndexError):
                        continue
                    if delta:
                        yield delta


class OpenAIEmbeddingProvider(EmbeddingProvider):
    name = "openai"

    def __init__(self, transport: httpx.BaseTransport | None = None):
        self.model = settings.OPENAI_EMBEDDING_MODEL
        self._base = settings.OPENAI_BASE_URL.rstrip("/")
        self._key = settings.OPENAI_API_KEY
        self.dim = settings.EMBEDDING_DIM
        self._transport = transport

    def embed(self, texts: list[str]) -> list[list[float]]:
        payload = {"model": self.model, "input": texts}
        if "text-embedding-3" in self.model:
            payload["dimensions"] = self.dim  # keep vectors consistent with EMBEDDING_DIM
        headers = {
            "Authorization": f"Bearer {self._key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=60, transport=self._transport) as client:
            resp = client.post(
                f"{self._base}/embeddings", headers=headers, json=payload
            )
            resp.raise_for_status()
            data = resp.json()
        return [item["embedding"] for item in data["data"]]

