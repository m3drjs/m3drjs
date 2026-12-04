"""Productivity Manager schemas."""
from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = ""
    color: str = "#3b82f6"
    status: str = "active"


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    color: str | None = None
    status: str | None = None


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    color: str
    status: str
    created_at: datetime
    task_count: int = 0


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str = ""
    project_id: int | None = None
    status: str = "todo"  # todo | in_progress | done
    priority: str = "medium"  # low | medium | high
    due_date: date | None = None
    order: int = 0


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    project_id: int | None = None
    status: str | None = None
    priority: str | None = None
    due_date: date | None = None
    order: int | None = None


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int | None = None
    title: str
    description: str
    status: str
    priority: str
    due_date: date | None = None
    order: int
    created_at: datetime
    updated_at: datetime


class KanbanColumn(BaseModel):
    status: str
    label: str
    tasks: list[TaskOut]


class ProductivityReport(BaseModel):
    total_tasks: int
    completed_tasks: int
    in_progress_tasks: int
    pending_tasks: int
    completion_rate: float
    by_priority: dict[str, int]
    overdue_tasks: int
    daily_created: list[dict]
    weekly_completed: list[dict]
