"""Smart Dashboard aggregation."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import models


def dashboard_summary(db: Session, user_id: int) -> dict:
    conv = db.scalar(
        select(func.count(models.Conversation.id)).where(models.Conversation.user_id == user_id)
    ) or 0
    docs = db.scalar(
        select(func.count(models.Document.id)).where(
            models.Document.user_id == user_id, models.Document.status == "ready"
        )
    ) or 0
    notes = db.scalar(
        select(func.count(models.Note.id)).where(models.Note.user_id == user_id)
    ) or 0
    tasks_total = db.scalar(
        select(func.count(models.Task.id)).where(models.Task.user_id == user_id)
    ) or 0
    tasks_done = db.scalar(
        select(func.count(models.Task.id)).where(
            models.Task.user_id == user_id, models.Task.status == "done"
        )
    ) or 0
    quizzes = db.scalar(
        select(func.count(models.Quiz.id)).where(models.Quiz.user_id == user_id)
    ) or 0
    flashcards = db.scalar(
        select(func.count(models.Flashcard.id)).where(models.Flashcard.user_id == user_id)
    ) or 0

    recent_docs = (
        db.execute(
            select(models.Document)
            .where(models.Document.user_id == user_id)
            .order_by(models.Document.created_at.desc())
            .limit(5)
        )
        .scalars()
        .all()
    )
    recent_conv = (
        db.execute(
            select(models.Conversation)
            .where(models.Conversation.user_id == user_id)
            .order_by(models.Conversation.updated_at.desc())
            .limit(5)
        )
        .scalars()
        .all()
    )
    pending_tasks = (
        db.execute(
            select(models.Task)
            .where(models.Task.user_id == user_id, models.Task.status != "done")
            .order_by(models.Task.due_date.asc().nullslast())
            .limit(5)
        )
        .scalars()
        .all()
    )

    return {
        "counts": {
            "conversations": conv,
            "documents": docs,
            "notes": notes,
            "tasks_total": tasks_total,
            "tasks_done": tasks_done,
            "quizzes": quizzes,
            "flashcards": flashcards,
        },
        "task_completion_rate": round(tasks_done / tasks_total, 3) if tasks_total else 0.0,
        "recent_documents": [
            {"id": d.id, "title": d.original_name, "status": d.status} for d in recent_docs
        ],
        "recent_conversations": [
            {"id": c.id, "title": c.title} for c in recent_conv
        ],
        "pending_tasks": [
            {"id": t.id, "title": t.title, "status": t.status, "priority": t.priority}
            for t in pending_tasks
        ],
    }
