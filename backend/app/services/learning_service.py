"""AI Learning Studio: quizzes, flashcards, study plans, progress."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import models


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def generate_quiz(db: Session, user_id: int, title: str, source_text: str, num_questions: int = 5) -> models.Quiz:
    """Build a multiple-choice quiz from source text.

    With the offline mock provider this uses a deterministic keyword-masking
    strategy; with a real LLM the provider can be swapped in.
    """
    sents = _sentences(source_text)[:80]
    quiz = models.Quiz(user_id=user_id, title=title, questions=[])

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

    quiz.questions = questions
    db.add(quiz)
    db.commit()
    db.refresh(quiz)
    return quiz


def generate_flashcards(db: Session, user_id: int, source_text: str, document_id: int | None = None, num: int = 5) -> list[models.Flashcard]:
    sents = _sentences(source_text)[:60]
    cards: list[models.Flashcard] = []
    for sent in sents:
        if len(cards) >= num:
            break
        words = [w for w in re.findall(r"[A-Za-z]{4,}", sent)]
        if len(words) < 5:
            continue
        term = max(set(words), key=words.count)
        front = re.sub(re.escape(term), "_____", sent, flags=re.IGNORECASE)
        back = term
        card = models.Flashcard(
            user_id=user_id, document_id=document_id, front=front, back=back
        )
        db.add(card)
        cards.append(card)
    db.commit()
    return cards


def create_study_plan(db: Session, user_id: int, title: str, goal: str, days: int = 7) -> models.StudyPlan:
    schedule = []
    focus_areas = [
        "Read & summarize core material",
        "Create flashcards from key concepts",
        "Take a practice quiz",
        "Review mistakes & reinforce",
        "Deep-dive on difficult topics",
        "Spaced repetition review",
        "Final self-assessment",
    ]
    for d in range(1, days + 1):
        focus = focus_areas[(d - 1) % len(focus_areas)]
        schedule.append({"day": d, "focus": focus, "minutes": 30 + (d % 3) * 15})
    plan = models.StudyPlan(
        user_id=user_id, title=title, goal=goal, schedule=schedule
    )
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
