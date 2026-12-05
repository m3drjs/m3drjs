"""Deterministic, dependency-free mock providers.

These produce *meaningful* outputs (not random noise) so that RAG, summaries,
quizzes and semantic search all behave correctly during tests and demos
without any external API.
"""
from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from collections.abc import Iterator

from app.ai.base import EmbeddingProvider, LLMProvider, Message

_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "of", "to", "in", "on", "for", "with",
    "is", "are", "was", "were", "be", "been", "being", "this", "that", "these",
    "those", "it", "its", "as", "at", "by", "from", "we", "you", "they", "he",
    "she", "our", "your", "their", "i", "me", "my", "not", "no", "yes", "do",
    "does", "did", "can", "will", "would", "should", "may", "might", "if",
    "then", "than", "so", "such", "into", "over", "about", "which", "who",
    "what", "when", "where", "how", "why", "all", "any", "each", "more", "most",
}


def _tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-zA-Z0-9]+", text.lower()) if t]


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _content_sentences(text: str, min_words: int = 5) -> list[str]:
    """Split on punctuation AND line breaks; drop headers / fragments."""
    out: list[str] = []
    for line in re.split(r"\n+", text):
        line = line.strip()
        if not line or re.match(r"^\[.*\]$", line):
            continue
        for sent in re.split(r"(?<=[.!?])\s+", line):
            sent = " ".join(sent.split())
            if len(sent.split()) >= min_words:
                out.append(sent)
    return out


def _stem(token: str) -> str:
    return token[:5] if len(token) > 5 else token


def _keywords(text: str) -> set[str]:
    return {_stem(t) for t in _tokenize(text) if t not in _STOPWORDS and len(t) > 2}


class MockEmbeddingProvider(EmbeddingProvider):
    name = "mock"
    model = "hash-bow-v1"
    dim: int = 384
    batch_size = 10_000

    def __init__(self, dim: int = 384, seed: int = 42):
        self.dim = dim
        self._seed = seed

    def _hash_bucket(self, token: str) -> int:
        h = hashlib.md5(token.encode("utf-8")).digest()
        return int.from_bytes(h[:4], "big") % self.dim

    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            vec = [0.0] * self.dim
            tokens = _tokenize(text)
            counts = Counter(t for t in tokens if t not in _STOPWORDS)
            if not counts:
                counts = Counter(tokens)  # fall back to all tokens
            norm = math.sqrt(sum(c * c for c in counts.values())) or 1.0
            for tok, c in counts.items():
                vec[self._hash_bucket(tok)] += c / norm
                # Prefix feature gives light morphology ("tech" ~ "technology").
                if len(tok) >= 4:
                    vec[self._hash_bucket("pre:" + tok[:4])] += 0.6 * c / norm
            # L2 normalize again to keep everything on the unit sphere
            mag = math.sqrt(sum(v * v for v in vec)) or 1.0
            vec = [v / mag for v in vec]
            vectors.append(vec)
        return vectors


class MockLLMProvider(LLMProvider):
    name = "mock"
    model = "mock-model"
    generative = False

    def __init__(self, seed: int = 42):
        self._seed = seed

    # ----- helpers -----------------------------------------------------
    def _extract_context(self, messages: list[Message]) -> str:
        for m in messages:
            if m.role == "system":
                # Context is usually injected after a marker line.
                if "CONTEXT:" in m.content:
                    return m.content.split("CONTEXT:", 1)[1]
        return ""

    def _last_user(self, messages: list[Message]) -> str:
        for m in reversed(messages):
            if m.role == "user":
                return m.content
        return ""

    # ----- public API --------------------------------------------------
    def complete(self, messages: list[Message], **kwargs) -> str:  # noqa: D401
        user_q = self._last_user(messages).strip()
        context = self._extract_context(messages).strip()

        if context:
            # Extractive RAG: rank context sentences by keyword overlap.
            sents = _content_sentences(context, min_words=4) or _sentences(context)
            q_keys = _keywords(user_q)
            scored = [
                (len(q_keys & _keywords(s)), i, s) for i, s in enumerate(sents)
            ]
            best = sorted([x for x in scored if x[0] > 0], key=lambda x: (-x[0], x[1]))[:3]
            if not best:
                best = scored[:2]
            best.sort(key=lambda x: x[1])
            bullets = "\n".join(f"- {s[:400]}" for _, _, s in best)
            return (
                f"Here is what I found in your documents:\n\n{bullets}\n\n"
                "_Answer extracted by the offline mock model — set AI_PROVIDER to "
                "openai, anthropic, gemini or ollama for generative answers._"
            )

        if "DOCUMENT:" in user_q:
            doc = user_q.split("DOCUMENT:", 1)[1]
            return self._structured_summary(doc)

        if user_q.lower().startswith("summarize"):
            return self._summarize(user_q)

        return (
            f"[mock] You said: \"{user_q}\". This is a deterministic response from the "
            "NEXUS AI offline mock provider. Connect a real LLM provider in settings "
            "to get generative answers."
        )

    def stream(self, messages: list[Message], **kwargs) -> Iterator[str]:  # noqa: D401
        text = self.complete(messages, **kwargs)
        # Stream word-by-word for a realistic token feel.
        for word in text.split(" "):
            yield word + " "

    # ----- document utilities -----------------------------------------
    def _summarize(self, text: str, max_sentences: int = 5) -> str:
        sents = _content_sentences(text, min_words=6) or _sentences(text)
        if not sents:
            return ""
        # Score sentences by keyword frequency.
        counts = Counter(
            t for t in _tokenize(" ".join(sents)) if t not in _STOPWORDS
        )
        scored = sorted(
            sents,
            key=lambda s: sum(counts.get(t, 0) for t in _tokenize(s)),
            reverse=True,
        )
        top = scored[:max_sentences]
        # Restore original order for readability.
        top = [s for s in sents if s in top]
        return " ".join(top)

    def extractive_summary(self, text: str) -> tuple[str, list[str]]:
        """Deterministic summary + key points (also the fallback for real models)."""
        summary = self._summarize(text, max_sentences=4) or "The document contains no extractable text."
        counts = Counter(
            t for t in _tokenize(text) if t not in _STOPWORDS and len(t) > 3 and not t.isdigit()
        )
        sents = _content_sentences(text, min_words=5) or _sentences(text)
        points: list[str] = []
        for term, _ in counts.most_common(15):
            for s in sents:
                if term in _tokenize(s) and s not in points and len(s) < 300:
                    points.append(s)
                    break
            if len(points) >= 5:
                break
        return summary, points

    def _structured_summary(self, text: str) -> str:
        summary, points = self.extractive_summary(text)
        bullets = "\n".join(f"- {p}" for p in points) or "- (no key points found)"
        return f"SUMMARY:\n{summary}\nKEY_POINTS:\n{bullets}"
