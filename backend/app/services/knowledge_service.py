"""Knowledge Vault: notes, categories, tags, semantic search."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.registry import get_embedder
from app.db import models
from app.services.vector_store import search as vector_search


def _resolve_tags(db: Session, user_id: int, tag_names: list[str]) -> list[models.Tag]:
    tags: list[models.Tag] = []
    for name in tag_names:
        name = name.strip().lower()
        if not name:
            continue
        tag = db.execute(
            select(models.Tag).where(
                models.Tag.user_id == user_id, models.Tag.name == name
            )
        ).scalar_one_or_none()
        if tag is None:
            tag = models.Tag(user_id=user_id, name=name)
            db.add(tag)
            db.flush()
        tags.append(tag)
    return tags


def create_note(db: Session, user: models.User, data) -> models.Note:
    note = models.Note(
        user_id=user.id,
        title=data.title,
        body=data.body,
        category_id=data.category_id,
        is_favorite=data.is_favorite,
    )
    note.embedding = get_embedder().embed([(data.title + " " + data.body)[:2000]])[0]
    note.tags = _resolve_tags(db, user.id, data.tags)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


def update_note(db: Session, note: models.Note, data) -> models.Note:
    if data.title is not None:
        note.title = data.title
    if data.body is not None:
        note.body = data.body
    if data.title is not None or data.body is not None:
        note.embedding = get_embedder().embed([(note.title + " " + note.body)[:2000]])[0]
    if data.category_id is not None:
        note.category_id = data.category_id
    if data.is_favorite is not None:
        note.is_favorite = data.is_favorite
    if data.tags is not None:
        note.tags = _resolve_tags(db, note.user_id, data.tags)
    db.commit()
    db.refresh(note)
    return note


def semantic_search(db: Session, user_id: int, query: str, k: int = 5):
    if not query.strip():
        return []
    qv = get_embedder().embed([query])[0]
    results = vector_search(models.Note, db, user_id=user_id, query_vector=qv, k=k)
    return [{"id": r.id, "title": r.title, "score": round(s, 4)} for s, r in results]


def related_notes(db: Session, note: models.Note, k: int = 4):
    if not note.embedding:
        return []
    results = vector_search(
        models.Note, db, user_id=note.user_id, query_vector=note.embedding, k=k + 1
    )
    out = []
    for s, r in results:
        if r.id == note.id:
            continue
        out.append({"id": r.id, "title": r.title, "score": round(s, 4)})
        if len(out) >= k:
            break
    return out


def get_note_or_404(db: Session, note_id: int, user_id: int) -> models.Note:
    note = db.get(models.Note, note_id)
    if note is None or note.user_id != user_id:
        from fastapi import HTTPException, status

        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    return note
