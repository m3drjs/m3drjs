"""Productivity Manager: projects, tasks, Kanban, reports."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select

from app.core.deps import CurrentUser, DbSession
from app.db import models
from app.schemas.common import MessageResponse
from app.schemas.task import (
    KanbanColumn,
    ProductivityReport,
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
    TaskCreate,
    TaskOut,
    TaskUpdate,
)
from app.services import productivity_service

router = APIRouter(prefix="/productivity", tags=["productivity"])


@router.post("/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, user: CurrentUser = None, db: DbSession = None):
    proj = models.Project(**payload.model_dump(), user_id=user.id)
    db.add(proj)
    db.commit()
    db.refresh(proj)
    return _project_out(proj, db)


@router.get("/projects", response_model=list[ProjectOut])
def list_projects(user: CurrentUser = None, db: DbSession = None):
    rows = db.execute(
        select(models.Project)
        .where(models.Project.user_id == user.id)
        .order_by(models.Project.created_at.desc())
    ).scalars().all()
    return [_project_out(p, db) for p in rows]


@router.get("/projects/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, user: CurrentUser = None, db: DbSession = None):
    proj = _get_project(db, project_id, user.id)
    return _project_out(proj, db)


@router.patch("/projects/{project_id}", response_model=ProjectOut)
def update_project(project_id: int, payload: ProjectUpdate, user: CurrentUser = None, db: DbSession = None):
    proj = _get_project(db, project_id, user.id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(proj, k, v)
    db.commit()
    db.refresh(proj)
    return _project_out(proj, db)


@router.delete("/projects/{project_id}", response_model=MessageResponse)
def delete_project(project_id: int, user: CurrentUser = None, db: DbSession = None):
    proj = _get_project(db, project_id, user.id)
    db.delete(proj)
    db.commit()
    return MessageResponse(detail="Project deleted")


@router.post("/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, user: CurrentUser = None, db: DbSession = None):
    _validate_task_fields(db, payload.model_dump(), user.id)
    task = models.Task(**payload.model_dump(), user_id=user.id)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(project_id: int | None = None, status_filter: str | None = None, user: CurrentUser = None, db: DbSession = None):
    stmt = select(models.Task).where(models.Task.user_id == user.id)
    if project_id is not None:
        stmt = stmt.where(models.Task.project_id == project_id)
    if status_filter:
        stmt = stmt.where(models.Task.status == status_filter)
    rows = db.execute(stmt.order_by(models.Task.order)).scalars().all()
    return rows


@router.get("/board", response_model=list[KanbanColumn])
def kanban(project_id: int | None = None, user: CurrentUser = None, db: DbSession = None):
    return productivity_service.kanban_board(db, user.id, project_id)


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(task_id: int, payload: TaskUpdate, user: CurrentUser = None, db: DbSession = None):
    task = productivity_service.get_task_or_404(db, task_id, user.id)
    changes = payload.model_dump(exclude_unset=True)
    _validate_task_fields(db, changes, user.id)
    for k, v in changes.items():
        setattr(task, k, v)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/tasks/{task_id}", response_model=MessageResponse)
def delete_task(task_id: int, user: CurrentUser = None, db: DbSession = None):
    task = productivity_service.get_task_or_404(db, task_id, user.id)
    db.delete(task)
    db.commit()
    return MessageResponse(detail="Task deleted")


@router.get("/report", response_model=ProductivityReport)
def report(user: CurrentUser = None, db: DbSession = None):
    return productivity_service.productivity_report(db, user.id)


def _get_project(db, project_id: int, user_id: int) -> models.Project:
    proj = db.get(models.Project, project_id)
    if proj is None or proj.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return proj


def _project_out(proj: models.Project, db) -> dict:
    count = db.execute(
        select(func.count(models.Task.id))
        .where(models.Task.project_id == proj.id)
    ).scalar() or 0
    return {
        "id": proj.id,
        "name": proj.name,
        "description": proj.description,
        "color": proj.color,
        "status": proj.status,
        "created_at": proj.created_at,
        "task_count": count,
    }


VALID_STATUSES = {"todo", "in_progress", "done"}
VALID_PRIORITIES = {"low", "medium", "high"}


def _validate_task_fields(db, data: dict, user_id: int) -> None:
    if data.get("status") is not None and data["status"] not in VALID_STATUSES:
        raise HTTPException(422, f"status must be one of {sorted(VALID_STATUSES)}")
    if data.get("priority") is not None and data["priority"] not in VALID_PRIORITIES:
        raise HTTPException(422, f"priority must be one of {sorted(VALID_PRIORITIES)}")
    if data.get("project_id") is not None:
        _get_project(db, data["project_id"], user_id)
