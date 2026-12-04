"""Knowledge Vault: notes, categories, tags, semantic search."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError

from app.core.deps import CurrentUser, DbSession
from app.db import models
from app.schemas.common import MessageResponse
from app.schemas.note import (
    CategoryCreate,
    CategoryOut,
    NoteCreate,
    NoteOut,
    NoteUpdate,
    RelatedNote,
)
from app.services import knowledge_service

router = APIRouter(prefix="/knowledge", tags=["knowledge-vault"])


@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, user: CurrentUser = None, db: DbSession = None):
    cat = models.Category(user_id=user.id, name=payload.name, color=payload.color)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@router.delete("/categories/{category_id}", response_model=MessageResponse)
def delete_category(category_id: int, user: CurrentUser = None, db: DbSession = None):
    cat = db.get(models.Category, category_id)
    if cat is None or cat.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")
    for n in cat.notes:
        n.category_id = None
    db.delete(cat)
    db.commit()
    return MessageResponse(detail="Category deleted")


@router.get("/tags", response_model=list[str])
def list_tags(user: CurrentUser = None, db: DbSession = None):
    rows = db.execute(
        select(models.Tag.name).where(models.Tag.user_id == user.id).order_by(models.Tag.name)
    ).scalars().all()
    return rows


def _check_category(db, category_id: int | None, user_id: int) -> None:
    if category_id is None:
        return
    cat = db.get(models.Category, category_id)
    if cat is None or cat.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(user: CurrentUser = None, db: DbSession = None):
    rows = db.execute(
        select(models.Category)
        .where(models.Category.user_id == user.id)
        .order_by(models.Category.name)
    ).scalars().all()
    return rows


@router.post("/notes", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
def create_note(payload: NoteCreate, user: CurrentUser = None, db: DbSession = None):
    _check_category(db, payload.category_id, user.id)
    try:
        note = knowledge_service.create_note(db, user, payload)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "A note with this title already exists")
    return _note_out(note, db)


@router.get("/notes", response_model=list[NoteOut])
def list_notes(
    favorite: bool | None = None,
    category_id: int | None = None,
    tag: str | None = None,
    query: str | None = None,
    user: CurrentUser = None,
    db: DbSession = None,
):
    stmt = select(models.Note).where(models.Note.user_id == user.id)
    if favorite is not None:
        stmt = stmt.where(models.Note.is_favorite == favorite)
    if category_id is not None:
        stmt = stmt.where(models.Note.category_id == category_id)
    if tag:
        stmt = stmt.join(models.Note.tags).where(models.Tag.name == tag.lower())
    if query:
        like = f"%{query}%"
        stmt = stmt.where(or_(models.Note.title.ilike(like), models.Note.body.ilike(like)))
    rows = db.execute(stmt.order_by(models.Note.updated_at.desc())).scalars().all()
    return [_note_out(n, db) for n in rows]


@router.get("/notes/search", response_model=list[RelatedNote])
def search_notes(q: str, k: int = 5, user: CurrentUser = None, db: DbSession = None):
    return knowledge_service.semantic_search(db, user.id, q, k)


@router.get("/notes/{note_id}", response_model=NoteOut)
def get_note(note_id: int, user: CurrentUser = None, db: DbSession = None):
    note = knowledge_service.get_note_or_404(db, note_id, user.id)
    return _note_out(note, db)


@router.patch("/notes/{note_id}", response_model=NoteOut)
def update_note(note_id: int, payload: NoteUpdate, user: CurrentUser = None, db: DbSession = None):
    note = knowledge_service.get_note_or_404(db, note_id, user.id)
    _check_category(db, payload.category_id, user.id)
    try:
        note = knowledge_service.update_note(db, note, payload)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "A note with this title already exists")
    return _note_out(note, db)


@router.delete("/notes/{note_id}", response_model=MessageResponse)
def delete_note(note_id: int, user: CurrentUser = None, db: DbSession = None):
    note = knowledge_service.get_note_or_404(db, note_id, user.id)
    db.delete(note)
    db.commit()
    return MessageResponse(detail="Note deleted")


@router.get("/notes/{note_id}/related", response_model=list[RelatedNote])
def related_notes(note_id: int, k: int = 4, user: CurrentUser = None, db: DbSession = None):
    note = knowledge_service.get_note_or_404(db, note_id, user.id)
    return knowledge_service.related_notes(db, note, k)


def _note_out(note: models.Note, db) -> dict:
    cat_name = None
    if note.category_id:
        cat = db.get(models.Category, note.category_id)
        cat_name = cat.name if cat else None
    return {
        "id": note.id,
        "title": note.title,
        "body": note.body,
        "category_id": note.category_id,
        "is_favorite": note.is_favorite,
        "meta": note.meta,
        "created_at": note.created_at,
        "updated_at": note.updated_at,
        "tags": [t.name for t in note.tags],
        "category_name": cat_name,
    }
