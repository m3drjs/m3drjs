"""Abstract interfaces for LLM and embedding providers.

Every provider implements these so the rest of the app is provider-agnostic.
The default ``mock`` provider requires no network or API keys, which keeps the
whole platform testable and demonstrable out of the box.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

import httpx


@dataclass
class Message:
    role: str  # system | user | assistant
    content: str
    meta: dict[str, Any] = field(default_factory=dict)


class ProviderError(RuntimeError):
    """Raised when an AI provider call fails (network, auth, quota, bad response).

    The message is safe to show to end users (it never includes API keys).
    """


def raise_for_status(provider: str, resp: httpx.Response) -> None:
    if resp.is_success:
        return
    try:
        resp.read()
        detail = resp.text[:300]
    except Exception:  # pragma: no cover - streaming body already consumed
        detail = ""
    hint = {401: "check the API key", 403: "access denied", 404: "check the model name / base URL", 429: "rate limit or quota exceeded"}.get(resp.status_code, "")
    msg = f"{provider} API error {resp.status_code}"
    if hint:
        msg += f" ({hint})"
    if detail:
        msg += f": {detail}"
    raise ProviderError(msg)


def http_call(provider: str, fn):
    """Run an HTTP operation, converting transport errors into ProviderError."""
    try:
        return fn()
    except ProviderError:
        raise
    except httpx.TimeoutException as e:
        raise ProviderError(f"{provider} request timed out") from e
    except httpx.HTTPError as e:
        raise ProviderError(f"{provider} connection failed: {e}") from e


def split_system(messages: list[Message]) -> tuple[str, list[Message]]:
    """Separate system prompts (joined) from the conversational turns."""
    system = "\n\n".join(m.content for m in messages if m.role == "system")
    return system, [m for m in messages if m.role != "system"]


def merge_turns(messages: list[Message]) -> list[Message]:
    """Merge consecutive same-role turns and ensure the first turn is from the user
    (required by Anthropic and Gemini)."""
    merged: list[Message] = []
    for m in messages:
        if merged and merged[-1].role == m.role:
            merged[-1] = Message(m.role, merged[-1].content + "\n\n" + m.content)
        else:
            merged.append(Message(m.role, m.content))
    if merged and merged[0].role != "user":
        merged.insert(0, Message("user", "(conversation continues)"))
    return merged


class LLMProvider(ABC):
    name: str = "base"
    model: str = "base"
    # False for the offline mock: services then use deterministic algorithms
    # instead of asking the model to write quizzes, plans, summaries, etc.
    generative: bool = True

    @abstractmethod
    def complete(
        self,
        messages: list[Message],
        *,
        temperature: float = 0.7,
        json_mode: bool = False,
        max_tokens: int | None = None,
    ) -> str:
        """Return a single completion. ``json_mode`` requests a JSON object when
        the provider supports it natively (prompts must still ask for JSON)."""

    @abstractmethod
    def stream(self, messages: list[Message], *, temperature: float = 0.7) -> Iterator[str]:
        """Yield completion chunks (tokens / sentences) for streaming."""


class EmbeddingProvider(ABC):
    name: str = "base"
    model: str = "base"
    dim: int = 384
    batch_size: int = 64

    @abstractmethod
    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed one batch (len(texts) <= batch_size)."""

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one embedding vector per input text (batched transparently)."""
        out: list[list[float]] = []
        for i in range(0, len(texts), self.batch_size):
            batch = [t if t.strip() else " " for t in texts[i : i + self.batch_size]]
            vectors = self._embed_batch(batch)
            if len(vectors) != len(batch):
                raise ProviderError(f"{self.name} returned {len(vectors)} embeddings for {len(batch)} inputs")
            out.extend(vectors)
        return out

    @property
    def identity(self) -> str:
        """Stable id stored next to vectors so stale embeddings can be detected."""
        return f"{self.name}:{self.model}"
