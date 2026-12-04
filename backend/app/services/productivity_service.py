"""Productivity Manager: projects, tasks, Kanban, reports."""
from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import models


def kanban_board(db: Session, user_id: int, project_id: int | None = None):
    stmt = select(models.Task).where(models.Task.user_id == user_id)
    if project_id is not None:
        stmt = stmt.where(models.Task.project_id == project_id)
    tasks = db.execute(stmt.order_by(models.Task.order)).scalars().all()
    columns = {
        "todo": [],
        "in_progress": [],
        "done": [],
    }
    labels = {"todo": "To Do", "in_progress": "In Progress", "done": "Done"}
    for t in tasks:
        if t.status not in columns:
            t.status = "todo"
        columns.setdefault(t.status, []).append(t)
    return [
        {"status": key, "label": labels.get(key, key), "tasks": columns[key]}
        for key in ["todo", "in_progress", "done"]
    ]


def productivity_report(db: Session, user_id: int) -> dict:
    tasks = db.execute(
        select(models.Task).where(models.Task.user_id == user_id)
    ).scalars().all()
    total = len(tasks)
    completed = [t for t in tasks if t.status == "done"]
    in_progress = [t for t in tasks if t.status == "in_progress"]
    pending = [t for t in tasks if t.status == "todo"]
    overdue = [
        t
        for t in tasks
        if t.due_date and t.due_date < date.today() and t.status != "done"
    ]
    by_priority = Counter(t.priority for t in tasks)

    # Daily created (last 7 days)
    today = date.today()
    daily_created = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        count = sum(1 for t in tasks if t.created_at.date() == day)
        daily_created.append({"date": day.isoformat(), "count": count})

    # Weekly completed (last 4 weeks)
    weekly_completed = []
    for i in range(3, -1, -1):
        start = today - timedelta(days=today.weekday()) - timedelta(weeks=i)
        end = start + timedelta(days=7)
        count = sum(1 for t in completed if start <= t.updated_at.date() < end)
        weekly_completed.append({"week": start.isoformat(), "count": count})

    return {
        "total_tasks": total,
        "completed_tasks": len(completed),
        "in_progress_tasks": len(in_progress),
        "pending_tasks": len(pending),
        "completion_rate": round(len(completed) / total, 3) if total else 0.0,
        "by_priority": dict(by_priority),
        "overdue_tasks": len(overdue),
        "daily_created": daily_created,
        "weekly_completed": weekly_completed,
    }


def get_task_or_404(db: Session, task_id: int, user_id: int) -> models.Task:
    task = db.get(models.Task, task_id)
    if task is None or task.user_id != user_id:
        from fastapi import HTTPException, status

        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task
