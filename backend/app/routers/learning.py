"""AI Learning Studio: quizzes, flashcards, study plans, sessions, progress."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.core.deps import CurrentUser, DbSession
from app.db import models
from app.schemas.common import MessageResponse
from app.schemas.learning import (
    FlashcardCreate,
    FlashcardOut,
    LearningProgress,
    LearningSessionCreate,
    LearningSessionOut,
    QuizCreate,
    QuizOut,
    StudyPlanCreate,
    StudyPlanOut,
)
from app.services import learning_service
from app.services.document_service import get_document_or_404

router = APIRouter(prefix="/learning", tags=["learning-studio"])


class QuizGenerateRequest(QuizCreate):
    text: str | None = Field(default=None, max_length=50000)


class FlashcardGenerateRequest(BaseModel):
    document_id: int | None = None
    text: str | None = Field(default=None, max_length=50000)
    count: int = Field(default=8, ge=1, le=30)


class QuizSubmitRequest(BaseModel):
    answers: list[int]


class FlashcardReviewRequest(BaseModel):
    # 0 = again, 1 = hard, 2 = good, 3 = easy
    rating: int = Field(ge=0, le=3)


def _source_parts(db, user_id: int, document_id: int | None, text: str | None) -> list[str]:
    """Source material as a list of passages (document chunks, or paragraphs of pasted text)."""
    if document_id is not None:
        doc = get_document_or_404(db, document_id, user_id)
        if not doc.chunks:
            raise HTTPException(status.HTTP_409_CONFLICT, "Document has no processed text yet.")
        return [c.content for c in sorted(doc.chunks, key=lambda c: c.index)]
    if text and text.strip():
        return [p for p in text.split("\n\n") if p.strip()] or [text]
    raise HTTPException(422, "Provide document_id or text.")


# ------------------------------- quizzes ----------------------------------
@router.post("/quizzes", response_model=QuizOut, status_code=status.HTTP_201_CREATED)
def generate_quiz(payload: QuizGenerateRequest, user: CurrentUser = None, db: DbSession = None):
    parts = _source_parts(db, user.id, payload.document_id, payload.text)
    quiz = learning_service.generate_quiz(
        db, user.id, payload.title, parts, payload.num_questions, document_id=payload.document_id
    )
    if not quiz.questions:
        db.delete(quiz)
        db.commit()
        raise HTTPException(422, "Not enough material to build a quiz. Provide a longer text.")
    return quiz


@router.get("/quizzes", response_model=list[QuizOut])
def list_quizzes(user: CurrentUser = None, db: DbSession = None):
    return db.execute(
        select(models.Quiz).where(models.Quiz.user_id == user.id).order_by(models.Quiz.created_at.desc())
    ).scalars().all()


def _get_quiz(db, quiz_id: int, user_id: int) -> models.Quiz:
    quiz = db.get(models.Quiz, quiz_id)
    if quiz is None or quiz.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Quiz not found")
    return quiz


@router.get("/quizzes/{quiz_id}", response_model=QuizOut)
def get_quiz(quiz_id: int, user: CurrentUser = None, db: DbSession = None):
    return _get_quiz(db, quiz_id, user.id)


@router.post("/quizzes/{quiz_id}/submit")
def submit_quiz(quiz_id: int, payload: QuizSubmitRequest, user: CurrentUser = None, db: DbSession = None):
    """Grade answers and record a learning session with the score."""
    quiz = _get_quiz(db, quiz_id, user.id)
    results = []
    correct = 0
    for i, q in enumerate(quiz.questions):
        given = payload.answers[i] if i < len(payload.answers) else -1
        ok = given == q["answer_index"]
        correct += ok
        results.append({"index": i, "correct": ok, "answer_index": q["answer_index"], "explanation": q.get("explanation", "")})
    total = len(quiz.questions) or 1
    score = round(correct / total, 3)
    db.add(models.LearningSession(user_id=user.id, duration_minutes=0, score=score, note=f"Quiz: {quiz.title}"))
    db.commit()
    return {"score": score, "correct": correct, "total": len(quiz.questions), "results": results}


@router.delete("/quizzes/{quiz_id}", response_model=MessageResponse)
def delete_quiz(quiz_id: int, user: CurrentUser = None, db: DbSession = None):
    db.delete(_get_quiz(db, quiz_id, user.id))
    db.commit()
    return MessageResponse(detail="Quiz deleted")


# ------------------------------ flashcards --------------------------------
@router.post("/flashcards", response_model=FlashcardOut, status_code=status.HTTP_201_CREATED)
def create_flashcard(payload: FlashcardCreate, user: CurrentUser = None, db: DbSession = None):
    if payload.document_id is not None:
        get_document_or_404(db, payload.document_id, user.id)
    card = models.Flashcard(user_id=user.id, **payload.model_dump())
    db.add(card)
    db.commit()
    db.refresh(card)
    return card


@router.post("/flashcards/generate", response_model=list[FlashcardOut], status_code=status.HTTP_201_CREATED)
def generate_flashcards(payload: FlashcardGenerateRequest, user: CurrentUser = None, db: DbSession = None):
    parts = _source_parts(db, user.id, payload.document_id, payload.text)
    return learning_service.generate_flashcards(db, user.id, parts, payload.document_id, payload.count)


@router.get("/flashcards", response_model=list[FlashcardOut])
def list_flashcards(document_id: int | None = None, user: CurrentUser = None, db: DbSession = None):
    stmt = select(models.Flashcard).where(models.Flashcard.user_id == user.id)
    if document_id is not None:
        stmt = stmt.where(models.Flashcard.document_id == document_id)
    return db.execute(stmt.order_by(models.Flashcard.created_at.desc())).scalars().all()


def _get_card(db, card_id: int, user_id: int) -> models.Flashcard:
    card = db.get(models.Flashcard, card_id)
    if card is None or card.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Flashcard not found")
    return card


@router.post("/flashcards/{card_id}/review", response_model=FlashcardOut)
def review_flashcard(card_id: int, payload: FlashcardReviewRequest, user: CurrentUser = None, db: DbSession = None):
    """Simple SM-2-style ease update."""
    card = _get_card(db, card_id, user.id)
    delta = {0: -0.3, 1: -0.15, 2: 0.0, 3: 0.15}[payload.rating]
    card.ease = round(max(1.3, min(3.0, card.ease + delta)), 2)
    card.last_reviewed = datetime.now(timezone.utc)
    db.commit()
    db.refresh(card)
    return card


@router.delete("/flashcards/{card_id}", response_model=MessageResponse)
def delete_flashcard(card_id: int, user: CurrentUser = None, db: DbSession = None):
    db.delete(_get_card(db, card_id, user.id))
    db.commit()
    return MessageResponse(detail="Flashcard deleted")


# ------------------------------ study plans -------------------------------
@router.post("/study-plans", response_model=StudyPlanOut, status_code=status.HTTP_201_CREATED)
def create_study_plan(payload: StudyPlanCreate, user: CurrentUser = None, db: DbSession = None):
    parts = _source_parts(db, user.id, payload.document_id, None) if payload.document_id is not None else None
    return learning_service.create_study_plan(db, user.id, payload.title, payload.goal, payload.days, parts)


@router.get("/study-plans", response_model=list[StudyPlanOut])
def list_study_plans(user: CurrentUser = None, db: DbSession = None):
    return db.execute(
        select(models.StudyPlan).where(models.StudyPlan.user_id == user.id).order_by(models.StudyPlan.created_at.desc())
    ).scalars().all()


@router.delete("/study-plans/{plan_id}", response_model=MessageResponse)
def delete_study_plan(plan_id: int, user: CurrentUser = None, db: DbSession = None):
    plan = db.get(models.StudyPlan, plan_id)
    if plan is None or plan.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Study plan not found")
    db.delete(plan)
    db.commit()
    return MessageResponse(detail="Study plan deleted")


# ------------------------------ sessions / progress -----------------------
@router.post("/sessions", response_model=LearningSessionOut, status_code=status.HTTP_201_CREATED)
def log_session(payload: LearningSessionCreate, user: CurrentUser = None, db: DbSession = None):
    if payload.study_plan_id is not None:
        plan = db.get(models.StudyPlan, payload.study_plan_id)
        if plan is None or plan.user_id != user.id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Study plan not found")
    s = models.LearningSession(user_id=user.id, **payload.model_dump())
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@router.get("/sessions", response_model=list[LearningSessionOut])
def list_sessions(user: CurrentUser = None, db: DbSession = None):
    return db.execute(
        select(models.LearningSession)
        .where(models.LearningSession.user_id == user.id)
        .order_by(models.LearningSession.created_at.desc())
    ).scalars().all()


@router.get("/progress", response_model=LearningProgress)
def progress(user: CurrentUser = None, db: DbSession = None):
    return learning_service.learning_progress(db, user.id)
