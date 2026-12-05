"""Reliable structured (JSON) output from any LLM.

Models sometimes wrap JSON in prose or code fences, or produce slightly invalid
structures. ``complete_json`` extracts the JSON, validates it with a caller
supplied function, and retries once with the validation error as feedback.
Callers fall back to deterministic algorithms when it returns ``None``.
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable
from typing import Any, TypeVar

from app.ai.base import LLMProvider, Message, ProviderError
from app.core.logging import get_logger

logger = get_logger("nexus.ai")
T = TypeVar("T")

_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def extract_json(text: str) -> Any:
    """Parse the first JSON object/array found in ``text``."""
    text = text.strip()
    candidates = [text]
    candidates += [m.strip() for m in _FENCE.findall(text)]
    for opener, closer in (("{", "}"), ("[", "]")):
        start, end = text.find(opener), text.rfind(closer)
        if 0 <= start < end:
            candidates.append(text[start : end + 1])
    for c in candidates:
        try:
            return json.loads(c)
        except (ValueError, TypeError):
            continue
    raise ValueError("no valid JSON found in model output")


def complete_json(
    llm: LLMProvider,
    system: str,
    user: str,
    validate: Callable[[Any], T],
    *,
    temperature: float = 0.4,
    retries: int = 1,
    max_tokens: int | None = None,
) -> T | None:
    """Ask ``llm`` for JSON and return ``validate(parsed)``; ``None`` on failure."""
    if not llm.generative:
        return None
    messages = [
        Message("system", system + "\n\nRespond with a single valid JSON object only — no prose, no markdown fences."),
        Message("user", user),
    ]
    for attempt in range(retries + 1):
        try:
            raw = llm.complete(messages, temperature=temperature, json_mode=True, max_tokens=max_tokens)
        except ProviderError as e:
            logger.warning("structured generation failed: %s", e)
            return None
        try:
            return validate(extract_json(raw))
        except (ValueError, KeyError, TypeError) as e:
            logger.info("invalid structured output (attempt %d): %s", attempt + 1, e)
            messages += [
                Message("assistant", raw[:4000]),
                Message("user", f"That output was invalid: {e}. Return corrected JSON that follows the schema exactly."),
            ]
    return None
