"""Provider registry / factory — selects providers from configuration."""
from __future__ import annotations

from functools import lru_cache

from app.ai.base import EmbeddingProvider, LLMProvider
from app.ai.mock import MockEmbeddingProvider, MockLLMProvider
from app.config import settings


def _build_llm() -> LLMProvider:
    if settings.AI_PROVIDER == "openai":
        from app.ai.openai_provider import OpenAILLMProvider

        if not settings.OPENAI_API_KEY:
            raise RuntimeError("OPENAI_API_KEY is required for the openai provider.")
        return OpenAILLMProvider()
    return MockLLMProvider(seed=settings.MOCK_SEED)


def _build_embedder() -> EmbeddingProvider:
    if settings.EMBEDDING_PROVIDER == "openai":
        from app.ai.openai_provider import OpenAIEmbeddingProvider

        if not settings.OPENAI_API_KEY:
            raise RuntimeError("OPENAI_API_KEY is required for the openai embedder.")
        return OpenAIEmbeddingProvider()
    return MockEmbeddingProvider(dim=settings.EMBEDDING_DIM, seed=settings.MOCK_SEED)


@lru_cache
def get_llm() -> LLMProvider:
    return _build_llm()


@lru_cache
def get_embedder() -> EmbeddingProvider:
    return _build_embedder()


def reset_providers() -> None:
    """Clear cached providers (used in tests after changing settings)."""
    get_llm.cache_clear()
    get_embedder.cache_clear()
