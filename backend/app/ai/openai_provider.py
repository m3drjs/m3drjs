"""OpenAI-compatible provider (chat + embeddings) using httpx."""
from __future__ import annotations

from collections.abc import Iterator

import httpx

from app.ai.base import EmbeddingProvider, LLMProvider, Message
from app.config import settings


def _to_dicts(messages: list[Message]) -> list[dict]:
    return [{"role": m.role, "content": m.content} for m in messages]


class OpenAILLMProvider(LLMProvider):
    name = "openai"

    def __init__(self):
        self.model = settings.OPENAI_MODEL
        self._base = settings.OPENAI_BASE_URL.rstrip("/")
        self._key = settings.OPENAI_API_KEY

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
        with httpx.Client(timeout=60) as client:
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
        with httpx.Client(timeout=60) as client:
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
                        chunk = __import__("json").loads(data)
                        delta = chunk["choices"][0]["delta"].get("content", "")
                        if delta:
                            yield delta
                    except Exception:
                        continue


class OpenAIEmbeddingProvider(EmbeddingProvider):
    name = "openai"

    def __init__(self):
        self.model = settings.OPENAI_EMBEDDING_MODEL
        self._base = settings.OPENAI_BASE_URL.rstrip("/")
        self._key = settings.OPENAI_API_KEY
        self.dim = settings.EMBEDDING_DIM

    def embed(self, texts: list[str]) -> list[list[float]]:
        payload = {"model": self.model, "input": texts}
        headers = {
            "Authorization": f"Bearer {self._key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=60) as client:
            resp = client.post(
                f"{self._base}/embeddings", headers=headers, json=payload
            )
            resp.raise_for_status()
            data = resp.json()
        return [item["embedding"] for item in data["data"]]


class NoApiKeyError(RuntimeError):
    pass
