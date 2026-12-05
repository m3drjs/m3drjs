"""Provider registry / factory — selects providers from configuration."""
from __future__ import annotations

from functools import lru_cache

from app.ai.base import EmbeddingProvider, LLMProvider, ProviderError
from app.ai.mock import MockEmbeddingProvider, MockLLMProvider
from app.config import settings

# Which settings key holds the API key for each provider (None = no key needed).
_KEYS = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "gemini": "GEMINI_API_KEY", "ollama": None}

_overrides: dict[str, object] = {}


def _require_key(provider: str) -> None:
    key_name = _KEYS.get(provider)
    if key_name and not getattr(settings, key_name):
        raise ProviderError(f"{key_name} is not set. Add it to your .env to use the '{provider}' provider.")


def build_llm(provider: str | None = None) -> LLMProvider:
    provider = provider or settings.AI_PROVIDER
    if provider == "mock":
        return MockLLMProvider(seed=settings.MOCK_SEED)
    _require_key(provider)
    if provider == "openai":
        from app.ai.openai_provider import OpenAILLMProvider

        return OpenAILLMProvider()
    if provider == "anthropic":
        from app.ai.anthropic_provider import AnthropicLLMProvider

        return AnthropicLLMProvider()
    if provider == "gemini":
        from app.ai.gemini_provider import GeminiLLMProvider

        return GeminiLLMProvider()
    if provider == "ollama":
        from app.ai.ollama_provider import OllamaLLMProvider

        return OllamaLLMProvider()
    raise ProviderError(f"Unknown AI_PROVIDER '{provider}'")


def build_embedder(provider: str | None = None) -> EmbeddingProvider:
    provider = provider or settings.EMBEDDING_PROVIDER
    if provider == "mock":
        return MockEmbeddingProvider(dim=settings.EMBEDDING_DIM, seed=settings.MOCK_SEED)
    _require_key(provider)
    if provider == "openai":
        from app.ai.openai_provider import OpenAIEmbeddingProvider

        return OpenAIEmbeddingProvider()
    if provider == "gemini":
        from app.ai.gemini_provider import GeminiEmbeddingProvider

        return GeminiEmbeddingProvider()
    if provider == "ollama":
        from app.ai.ollama_provider import OllamaEmbeddingProvider

        return OllamaEmbeddingProvider()
    raise ProviderError(f"Unknown EMBEDDING_PROVIDER '{provider}'")


@lru_cache
def _cached_llm() -> LLMProvider:
    return build_llm()


@lru_cache
def _cached_embedder() -> EmbeddingProvider:
    return build_embedder()


def get_llm() -> LLMProvider:
    return _overrides.get("llm") or _cached_llm()  # type: ignore[return-value]


def get_embedder() -> EmbeddingProvider:
    return _overrides.get("embedder") or _cached_embedder()  # type: ignore[return-value]


def override_providers(llm: LLMProvider | None = None, embedder: EmbeddingProvider | None = None) -> None:
    """Swap providers at runtime (used by tests). Pass nothing to reset."""
    _overrides.clear()
    if llm is not None:
        _overrides["llm"] = llm
    if embedder is not None:
        _overrides["embedder"] = embedder


def reset_providers() -> None:
    override_providers()
    _cached_llm.cache_clear()
    _cached_embedder.cache_clear()


def describe() -> dict:
    """Public, secret-free description of the active AI configuration."""
    out: dict = {}
    try:
        llm = get_llm()
        out["llm"] = {"provider": llm.name, "model": llm.model, "generative": llm.generative, "ok": True}
    except ProviderError as e:
        out["llm"] = {"provider": settings.AI_PROVIDER, "model": None, "generative": False, "ok": False, "error": str(e)}
    try:
        emb = get_embedder()
        out["embeddings"] = {
            "provider": emb.name, "model": emb.model, "dim": emb.dim, "identity": emb.identity, "ok": True,
        }
    except ProviderError as e:
        out["embeddings"] = {
            "provider": settings.EMBEDDING_PROVIDER, "model": None, "dim": settings.EMBEDDING_DIM,
            "identity": None, "ok": False, "error": str(e),
        }
    return out
