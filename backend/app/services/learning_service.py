"""AI Learning Studio: quizzes, flashcards, study plans, progress."""
from __future__ import annotations

import hashlib
import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.registry import get_llm
from app.db import models
from app.services import ai_generation


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def _rule_quiz(source_text: str, num_questions: int) -> list[dict]:
    """Deterministic cloze-style quiz (used offline / as a fallback)."""
    sents = _sentences(source_text)[:80]

    questions = []
    used = 0
    for sent in sents:
        if used >= num_questions:
            break
        words = [w for w in re.findall(r"[A-Za-z]{4,}", sent)]
        if len(words) < 5:
            continue
        # Pick a content word to ask about.
        answer = max(set(words), key=words.count)
        options = [answer]
        # Generate distractors from other sentences.
        distractors = []
        for other in sents:
            for w in re.findall(r"[A-Za-z]{4,}", other):
                if w.lower() != answer.lower() and w not in options and w not in distractors:
                    distractors.append(w)
                if len(distractors) >= 3:
                    break
            if len(distractors) >= 3:
                break
        if len(distractors) < 3:
            continue
        options += distractors[:3]
        # Shuffle deterministically.
        opts = sorted(options, key=lambda x: hashlib.md5(x.encode()).hexdigest())
        answer_index = opts.index(answer)
        question = re.sub(re.escape(answer), "_____", sent, flags=re.IGNORECASE)
        questions.append({
            "question": f"Fill in the blank: {question}",
            "options": opts,
            "answer_index": answer_index,
            "explanation": f"The missing word is \"{answer}\".",
        })
        used += 1

    # Fallback: if not enough sentences, ask generic questions.
    while len(questions) < min(num_questions, 1):
        questions.append({
            "question": "What is the main topic of this document?",
            "options": ["The document content", "Unrelated topic A", "Unrelated topic B", "Unrelated topic C"],
            "answer_index": 0,
            "explanation": "Based on the provided material.",
        })

    return questions


def _rule_cards(source_text: str, num: int) -> list[dict]:
    """Deterministic cloze flashcards (used offline / as a fallback)."""
    cards: list[dict] = []
    for sent in _sentences(source_text)[:60]:
        if len(cards) >= num:
            break
        words = re.findall(r"[A-Za-z]{4,}", sent)
        if len(words) < 5:
            continue
        term = max(set(words), key=words.count)
        cards.append({"front": re.sub(re.escape(term), "_____", sent, flags=re.IGNORECASE), "back": term})
    return cards


_FOCUS_AREAS = [
    ("Read & summarize core material", ["Skim the material end to end", "Write a one-paragraph summary"]),
    ("Create flashcards from key concepts", ["List 10 key terms", "Turn each into a flashcard"]),
    ("Take a practice quiz", ["Generate a quiz", "Note every question you missed"]),
    ("Review mistakes & reinforce", ["Re-read sections behind missed questions", "Explain them in your own words"]),
    ("Deep-dive on difficult topics", ["Pick the two hardest topics", "Find an example or exercise for each"]),
    ("Spaced repetition review", ["Review all flashcards", "Re-rate cards honestly"]),
    ("Final self-assessment", ["Take a fresh quiz", "Write down remaining gaps"]),
]


def _rule_plan(days: int) -> list[dict]:
    return [
        {
            "day": d,
            "focus": _FOCUS_AREAS[(d - 1) % len(_FOCUS_AREAS)][0],
            "minutes": 30 + (d % 3) * 15,
            "tasks": _FOCUS_AREAS[(d - 1) % len(_FOCUS_AREAS)][1],
        }
        for d in range(1, days + 1)
    ]


def _meta(llm_used: bool) -> dict:
    llm = get_llm()
    if llm_used:
        return {"generator": "llm", "provider": llm.name, "model": llm.model}
    return {"generator": "rules", "provider": "builtin", "model": "rule-based"}


# ----------------------------------------------------------------- public API
def generate_quiz(
    db: Session, user_id: int, title: str, parts: list[str], num_questions: int = 5, document_id: int | None = None
) -> models.Quiz:
    """Quiz written by the configured LLM; deterministic cloze quiz as fallback."""
    questions = ai_generation.llm_quiz(get_llm(), ai_generation.sample_material(parts), num_questions, title)
    used_llm = questions is not None
    if not used_llm:
        questions = _rule_quiz(" ".join(parts), num_questions)
    quiz = models.Quiz(user_id=user_id, title=title, document_id=document_id, questions=questions, meta=_meta(used_llm))
    db.add(quiz)
    db.commit()
    db.refresh(quiz)
    return quiz


def generate_flashcards(
    db: Session, user_id: int, parts: list[str], document_id: int | None = None, num: int = 5
) -> list[models.Flashcard]:
    data = ai_generation.llm_flashcards(get_llm(), ai_generation.sample_material(parts), num)
    used_llm = data is not None
    if not used_llm:
        data = _rule_cards(" ".join(parts), num)
    meta = _meta(used_llm)
    cards = [
        models.Flashcard(user_id=user_id, document_id=document_id, front=c["front"], back=c["back"], meta=meta)
        for c in data
    ]
    db.add_all(cards)
    db.commit()
    for c in cards:
        db.refresh(c)
    return cards


def create_study_plan(
    db: Session, user_id: int, title: str, goal: str, days: int = 7, parts: list[str] | None = None
) -> models.StudyPlan:
    material = ai_generation.sample_material(parts, limit=8000) if parts else ""
    schedule = ai_generation.llm_study_plan(get_llm(), title, goal, days, material)
    used_llm = schedule is not None
    if not used_llm:
        schedule = _rule_plan(days)
    plan = models.StudyPlan(user_id=user_id, title=title, goal=goal, schedule=schedule, meta=_meta(used_llm))
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


def learning_progress(db: Session, user_id: int) -> dict:
    fc = db.scalar(select(func.count(models.Flashcard.id)).where(models.Flashcard.user_id == user_id)) or 0
    qz = db.scalar(select(func.count(models.Quiz.id)).where(models.Quiz.user_id == user_id)) or 0
    sp = db.scalar(select(func.count(models.StudyPlan.id)).where(models.StudyPlan.user_id == user_id)) or 0
    sess = db.execute(select(models.LearningSession).where(models.LearningSession.user_id == user_id)).scalars().all()
    total_minutes = sum(s.duration_minutes for s in sess)
    avg_score = round(sum(s.score for s in sess) / len(sess), 3) if sess else 0.0
    return {
        "total_flashcards": fc,
        "total_quizzes": qz,
        "total_study_plans": sp,
        "total_sessions": len(sess),
        "total_minutes": total_minutes,
        "average_score": avg_score,
    }
