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


@dataclass
class Message:
    role: str  # system | user | assistant
    content: str
    meta: dict[str, Any] = field(default_factory=dict)


class LLMProvider(ABC):
    name: str = "base"
    model: str = "base"

    @abstractmethod
    def complete(self, messages: list[Message], **kwargs: Any) -> str:
        """Return a single completion for the given conversation."""

    @abstractmethod
    def stream(self, messages: list[Message], **kwargs: Any) -> Iterator[str]:
        """Yield completion chunks (tokens / sentences) for streaming."""


class EmbeddingProvider(ABC):
    name: str = "base"
    dim: int = 384

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one embedding vector per input text."""
