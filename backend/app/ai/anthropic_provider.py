"""Anthropic (Claude) chat provider via the Messages API.

Anthropic does not offer an embeddings API, so pair it with another
``EMBEDDING_PROVIDER`` (mock, openai, gemini or ollama).
"""
from __future__ import annotations

import json
from collections.abc import Iterator

import httpx

from app.ai.base import LLMProvider, Message, ProviderError, http_call, merge_turns, raise_for_status, split_system
from app.ai.openai_provider import iter_sse_data
from app.config import settings


class AnthropicLLMProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, transport: httpx.BaseTransport | None = None):
        self.model = settings.ANTHROPIC_MODEL
        self._base = settings.ANTHROPIC_BASE_URL.rstrip("/")
        self._key = settings.ANTHROPIC_API_KEY
        self._transport = transport

    def _headers(self) -> dict:
        return {
            "x-api-key": self._key,
            "anthropic-version": settings.ANTHROPIC_VERSION,
            "content-type": "application/json",
        }

    def _payload(self, messages: list[Message], temperature: float, max_tokens: int | None, stream: bool) -> dict:
        system, turns = split_system(messages)
        payload = {
            "model": self.model,
            "max_tokens": max_tokens or settings.AI_MAX_TOKENS,
            "temperature": temperature,
            "messages": [{"role": m.role, "content": m.content} for m in merge_turns(turns)],
            "stream": stream,
        }
        if system:
            payload["system"] = system
        return payload

    def complete(self, messages, *, temperature=0.7, json_mode=False, max_tokens=None) -> str:
        payload = self._payload(messages, temperature, max_tokens, False)

        def call():
            with httpx.Client(timeout=settings.AI_TIMEOUT_SECONDS, transport=self._transport) as client:
                resp = client.post(f"{self._base}/v1/messages", headers=self._headers(), json=payload)
                raise_for_status(self.name, resp)
                data = resp.json()
            blocks = data.get("content") or []
            return "".join(b.get("text", "") for b in blocks if b.get("type") == "text")

        return http_call(self.name, call)

    def stream(self, messages, *, temperature=0.7) -> Iterator[str]:
        payload = self._payload(messages, temperature, None, True)
        try:
            with httpx.Client(timeout=settings.AI_TIMEOUT_SECONDS, transport=self._transport) as client:
                with client.stream("POST", f"{self._base}/v1/messages", headers=self._headers(), json=payload) as resp:
                    raise_for_status(self.name, resp)
                    for data in iter_sse_data(resp):
                        try:
                            event = json.loads(data)
                        except ValueError:
                            continue
                        etype = event.get("type")
                        if etype == "content_block_delta":
                            text = (event.get("delta") or {}).get("text", "")
                            if text:
                                yield text
                        elif etype == "error":
                            raise ProviderError(f"{self.name} stream error: {event.get('error', {}).get('message', 'unknown')}")
                        elif etype == "message_stop":
                            break
        except httpx.HTTPError as e:
            raise ProviderError(f"{self.name} connection failed: {e}") from e
