"""LLM-powered content generation with strict validation.

Each generator returns ``None`` when the active model is not generative (the
offline mock) or fails to produce valid output; callers then fall back to the
deterministic algorithms, so features never break.
"""
from __future__ import annotations

import random
from typing import Any

from app.ai.base import LLMProvider, Message, ProviderError
from app.ai.structured import complete_json
from app.core.logging import get_logger

logger = get_logger("nexus.ai")

MATERIAL_LIMIT = 14_000  # characters of source material per request
SECTION_SIZE = 10_000  # characters per map step when summarizing long documents
MAX_SECTIONS = 8


# ------------------------------------------------------------------ helpers
def sample_material(parts: list[str], limit: int = MATERIAL_LIMIT) -> str:
    """Join parts; if too long, take evenly spaced parts so the whole document
    (not only its beginning) is represented."""
    joined = "\n\n".join(p.strip() for p in parts if p.strip())
    if len(joined) <= limit or len(parts) <= 1:
        return joined[:limit]
    avg = max(1, len(joined) // len(parts))
    keep = max(1, limit // (avg + 2))
    step = len(parts) / keep
    picked = [parts[int(i * step)] for i in range(keep)]
    return "\n\n[…]\n\n".join(p.strip() for p in picked)[:limit]


def _clean_str(value: Any, field: str, max_len: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"'{field}' must be a non-empty string")
    return " ".join(value.split())[:max_len]


def _items(data: Any, key: str) -> list:
    if isinstance(data, dict):
        data = data.get(key)
    if not isinstance(data, list) or not data:
        raise ValueError(f"expected a non-empty '{key}' array")
    return data


# ------------------------------------------------------------------ quizzes
QUIZ_SYSTEM = (
    "You are an expert teacher who writes high-quality multiple-choice assessments. "
    "Questions test understanding of key concepts (not trivia or page numbers), are answerable "
    "from the material alone, have exactly one correct option, and use plausible distractors "
    "of similar length. Each explanation states why the answer is correct."
)


def _validate_questions(n: int):
    def validate(data: Any) -> list[dict]:
        out: list[dict] = []
        for q in _items(data, "questions"):
            try:
                question = _clean_str(q.get("question"), "question", 500)
                options = q.get("options")
                if not isinstance(options, list) or len(options) != 4:
                    raise ValueError("each question needs exactly 4 options")
                options = [_clean_str(o, "option", 200) for o in options]
                if len({o.lower() for o in options}) != 4:
                    raise ValueError("options must be distinct")
                answer = q.get("answer_index")
                if isinstance(answer, str) and answer.strip().isdigit():
                    answer = int(answer)
                if not isinstance(answer, int) or not 0 <= answer < 4:
                    raise ValueError("answer_index must be 0-3")
                explanation = q.get("explanation") or ""
                explanation = " ".join(str(explanation).split())[:600]
            except (ValueError, AttributeError):
                continue  # drop individual bad questions
            out.append({"question": question, "options": options, "answer_index": answer, "explanation": explanation})
        if len(out) < max(1, (n + 1) // 2):
            raise ValueError(f"only {len(out)} valid questions out of {n} requested")
        return out[:n]

    return validate


def _shuffle_options(questions: list[dict], seed: str) -> list[dict]:
    """LLMs over-use option A — shuffle deterministically and remap the answer."""
    rng = random.Random(seed)
    result = []
    for q in questions:
        order = list(range(4))
        rng.shuffle(order)
        result.append({
            **q,
            "options": [q["options"][i] for i in order],
            "answer_index": order.index(q["answer_index"]),
        })
    return result


def llm_quiz(llm: LLMProvider, material: str, n: int, title: str = "") -> list[dict] | None:
    user = (
        f"Write {n} multiple-choice questions{f' for a quiz titled {title!r}' if title else ''} based on the material.\n"
        'Schema: {"questions": [{"question": str, "options": [str, str, str, str], '
        '"answer_index": 0-3, "explanation": str}]}\n\n'
        f"MATERIAL:\n{material}"
    )
    qs = complete_json(llm, QUIZ_SYSTEM, user, _validate_questions(n))
    return _shuffle_options(qs, seed=title + material[:200]) if qs else None


# ----------------------------------------------------------------- flashcards
CARDS_SYSTEM = (
    "You create effective spaced-repetition flashcards. Each card tests ONE atomic fact or concept. "
    "The front is a clear, specific question; the back is a concise answer (one or two sentences). "
    "Avoid yes/no questions and avoid cards that can be answered without knowing the material."
)


def _validate_cards(n: int):
    def validate(data: Any) -> list[dict]:
        out = []
        for c in _items(data, "cards"):
            try:
                out.append({"front": _clean_str(c.get("front"), "front", 400), "back": _clean_str(c.get("back"), "back", 600)})
            except (ValueError, AttributeError):
                continue
        if not out:
            raise ValueError("no valid cards")
        return out[:n]

    return validate


def llm_flashcards(llm: LLMProvider, material: str, n: int) -> list[dict] | None:
    user = (
        f"Create {n} flashcards covering the most important ideas in the material.\n"
        'Schema: {"cards": [{"front": str, "back": str}]}\n\n'
        f"MATERIAL:\n{material}"
    )
    return complete_json(llm, CARDS_SYSTEM, user, _validate_cards(n))


# ---------------------------------------------------------------- study plans
PLAN_SYSTEM = (
    "You are a learning coach who designs realistic, progressive study plans. Each day has a clear focus, "
    "a time budget between 15 and 180 minutes, and 2-4 concrete, actionable tasks. Build from fundamentals to "
    "application, schedule review/spaced repetition, and end with a self-assessment."
)


def _validate_plan(days: int):
    def validate(data: Any) -> list[dict]:
        items = _items(data, "schedule")
        out = []
        for i, d in enumerate(items[:days], start=1):
            focus = _clean_str(d.get("focus"), "focus", 200)
            try:
                minutes = int(d.get("minutes", 45))
            except (TypeError, ValueError):
                minutes = 45
            tasks = d.get("tasks") or []
            tasks = [" ".join(str(t).split())[:200] for t in tasks if str(t).strip()][:5] if isinstance(tasks, list) else []
            out.append({"day": i, "focus": focus, "minutes": max(15, min(180, minutes)), "tasks": tasks})
        if len(out) < days:
            raise ValueError(f"schedule has {len(out)} days, expected {days}")
        return out

    return validate


def llm_study_plan(llm: LLMProvider, title: str, goal: str, days: int, material: str = "") -> list[dict] | None:
    user = (
        f"Create a {days}-day study plan.\nTitle: {title}\nGoal: {goal or 'master the topic'}\n"
        'Schema: {"schedule": [{"day": int, "focus": str, "minutes": int, "tasks": [str]}]} '
        f"with exactly {days} entries."
    )
    if material:
        user += f"\n\nBase the plan on this material:\n{material}"
    return complete_json(llm, PLAN_SYSTEM, user, _validate_plan(days))


# ------------------------------------------------------------------ summaries
SUMMARY_SYSTEM = (
    "You summarize documents accurately and concisely. Use only information in the text. "
    "The summary is 3-6 sentences capturing purpose, main arguments and conclusions; key points are "
    "5-8 specific, self-contained takeaways (facts, findings, requirements, numbers)."
)


def _validate_summary(data: Any) -> tuple[str, list[str]]:
    if not isinstance(data, dict):
        raise ValueError("expected an object")
    summary = _clean_str(data.get("summary"), "summary", 3000)
    points = data.get("key_points") or []
    if not isinstance(points, list):
        raise ValueError("key_points must be an array")
    points = [" ".join(str(p).split())[:400] for p in points if str(p).strip()][:8]
    return summary, points


def llm_summary(llm: LLMProvider, sections: list[str]) -> tuple[str, list[str]] | None:
    """Map-reduce summarization so long documents are covered end to end."""
    if not llm.generative or not sections:
        return None
    full = "\n\n".join(sections)
    if len(full) > SECTION_SIZE * 1.5:
        # Map: condense each section into notes.
        groups: list[str] = []
        buf = ""
        for s in sections:
            if buf and len(buf) + len(s) > SECTION_SIZE:
                groups.append(buf)
                buf = ""
            buf += s + "\n\n"
        if buf:
            groups.append(buf)
        if len(groups) > MAX_SECTIONS:
            step = len(groups) / MAX_SECTIONS
            groups = [groups[int(i * step)] for i in range(MAX_SECTIONS)]
        notes = []
        for i, g in enumerate(groups, start=1):
            try:
                notes.append(
                    llm.complete(
                        [
                            Message("system", "Extract the essential facts, arguments and conclusions as terse bullet notes."),
                            Message("user", f"Section {i} of {len(groups)}:\n\n{g}"),
                        ],
                        temperature=0.2,
                        max_tokens=800,
                    )
                )
            except ProviderError as e:
                logger.warning("section summary failed: %s", e)
                return None
        material = "\n\n".join(f"SECTION {i} NOTES:\n{n}" for i, n in enumerate(notes, start=1))
        intro = "Below are notes covering every section of a long document. Summarize the whole document."
    else:
        material, intro = full, "Summarize this document."
    user = f'{intro}\nSchema: {{"summary": str, "key_points": [str]}}\n\nDOCUMENT:\n{material}'
    return complete_json(llm, SUMMARY_SYSTEM, user, _validate_summary, temperature=0.2)


# ---------------------------------------------------------------- RAG prompts
def rag_system_prompt(context_blocks: list[str]) -> str:
    """System prompt for grounded answers. The ``CONTEXT:`` marker is also what
    the offline mock model looks for."""
    numbered = "\n\n".join(f"[{i}] {b}" for i, b in enumerate(context_blocks, start=1))
    return (
        "You are NEXUS AI, a helpful assistant. Answer the user's question using ONLY the numbered sources below. "
        "Cite sources inline like [1] or [2][3]. If the sources do not contain the answer, say so clearly instead of "
        "guessing. Be concise and well structured (use short paragraphs or bullet points).\n\n"
        f"CONTEXT:\n{numbered}"
    )
