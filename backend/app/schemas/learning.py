"""AI Learning Studio schemas."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class QuizQuestion(BaseModel):
    question: str
    options: list[str]
    answer_index: int
    explanation: str = ""


class QuizCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    document_id: int | None = None
    num_questions: int = Field(default=5, ge=1, le=20)


class QuizOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    document_id: int | None = None
    questions: list[dict] = []
    meta: dict | None = None
    created_at: datetime


class FlashcardCreate(BaseModel):
    front: str
    back: str
    document_id: int | None = None


class FlashcardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int | None = None
    front: str
    back: str
    last_reviewed: datetime | None = None
    ease: float
    meta: dict | None = None
    created_at: datetime


class StudyPlanCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    goal: str = ""
    days: int = Field(default=7, ge=1, le=30)
    # Optional: tailor the plan to one of the user's documents.
    document_id: int | None = None


class StudyPlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    goal: str
    schedule: list[dict] = []
    meta: dict | None = None
    created_at: datetime


class LearningSessionCreate(BaseModel):
    study_plan_id: int | None = None
    duration_minutes: int = 0
    score: float = 0.0
    note: str = ""


class LearningSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    study_plan_id: int | None = None
    duration_minutes: int
    score: float
    note: str
    created_at: datetime


class LearningProgress(BaseModel):
    total_flashcards: int
    total_quizzes: int
    total_study_plans: int
    total_sessions: int
    total_minutes: int
    average_score: float
