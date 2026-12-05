"""Google Gemini provider (Generative Language API): chat + embeddings."""
from __future__ import annotations

import json
from collections.abc import Iterator

import httpx

from app.ai.base import (
    EmbeddingProvider,
    LLMProvider,
    Message,
    ProviderError,
    http_call,
    merge_turns,
    raise_for_status,
    split_system,
)
from app.ai.openai_provider import iter_sse_data
from app.config import settings


def _headers() -> dict:
    return {"x-goog-api-key": settings.GEMINI_API_KEY, "Content-Type": "application/json"}


def _text_of(data: dict) -> str:
    candidates = data.get("candidates") or []
    if not candidates:
        reason = (data.get("promptFeedback") or {}).get("blockReason")
        if reason:
            raise ProviderError(f"gemini blocked the request ({reason})")
        return ""
    parts = (candidates[0].get("content") or {}).get("parts") or []
    return "".join(p.get("text", "") for p in parts)


class GeminiLLMProvider(LLMProvider):
    name = "gemini"

    def __init__(self, transport: httpx.BaseTransport | None = None):
        self.model = settings.GEMINI_MODEL
        self._base = settings.GEMINI_BASE_URL.rstrip("/")
        self._transport = transport

    def _payload(self, messages: list[Message], temperature: float, json_mode: bool, max_tokens: int | None) -> dict:
        system, turns = split_system(messages)
        config: dict = {"temperature": temperature, "maxOutputTokens": max_tokens or settings.AI_MAX_TOKENS}
        if json_mode:
            config["responseMimeType"] = "application/json"
        payload: dict = {
            "contents": [
                {"role": "model" if m.role == "assistant" else "user", "parts": [{"text": m.content}]}
                for m in merge_turns(turns)
            ],
            "generationConfig": config,
        }
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        return payload

    def complete(self, messages, *, temperature=0.7, json_mode=False, max_tokens=None) -> str:
        payload = self._payload(messages, temperature, json_mode, max_tokens)

        def call():
            with httpx.Client(timeout=settings.AI_TIMEOUT_SECONDS, transport=self._transport) as client:
                resp = client.post(f"{self._base}/models/{self.model}:generateContent", headers=_headers(), json=payload)
                raise_for_status(self.name, resp)
                return _text_of(resp.json())

        return http_call(self.name, call)

    def stream(self, messages, *, temperature=0.7) -> Iterator[str]:
        payload = self._payload(messages, temperature, False, None)
        url = f"{self._base}/models/{self.model}:streamGenerateContent?alt=sse"
        try:
            with httpx.Client(timeout=settings.AI_TIMEOUT_SECONDS, transport=self._transport) as client:
                with client.stream("POST", url, headers=_headers(), json=payload) as resp:
                    raise_for_status(self.name, resp)
                    for data in iter_sse_data(resp):
                        try:
                            text = _text_of(json.loads(data))
                        except ValueError:
                            continue
                        if text:
                            yield text
        except httpx.HTTPError as e:
            raise ProviderError(f"{self.name} connection failed: {e}") from e


class GeminiEmbeddingProvider(EmbeddingProvider):
    name = "gemini"
    batch_size = 100  # API limit per batchEmbedContents call

    def __init__(self, transport: httpx.BaseTransport | None = None):
        self.model = settings.GEMINI_EMBEDDING_MODEL
        self._base = settings.GEMINI_BASE_URL.rstrip("/")
        self.dim = settings.EMBEDDING_DIM
        self._transport = transport

    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        model_path = f"models/{self.model}"
        payload = {
            "requests": [
                {"model": model_path, "content": {"parts": [{"text": t}]}, "outputDimensionality": self.dim}
                for t in texts
            ]
        }

        def call():
            with httpx.Client(timeout=settings.AI_TIMEOUT_SECONDS, transport=self._transport) as client:
                resp = client.post(f"{self._base}/{model_path}:batchEmbedContents", headers=_headers(), json=payload)
                raise_for_status(self.name, resp)
                return [e["values"] for e in resp.json()["embeddings"]]

        return http_call(self.name, call)
