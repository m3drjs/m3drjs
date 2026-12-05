"""Re-embed a user's documents and notes with the current embedding provider.

Needed after changing EMBEDDING_PROVIDER / model: vectors from different
models live in different spaces and cannot be compared.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.registry import get_embedder
from app.db import models

BATCH = 64


def embedding_status(db: Session, user_id: int) -> dict:
    """Count stored vectors whose size does not match the active embedder."""
    dim = get_embedder().dim
    stale = total = 0
    for model_cls in (models.DocumentChunk, models.Note):
        for (emb,) in db.execute(select(model_cls.embedding).where(model_cls.user_id == user_id)):
            total += 1
            if not emb or len(emb) != dim:
                stale += 1
    return {"vectors": total, "stale": stale, "dim": dim}


def reindex_user(db: Session, user_id: int) -> dict:
    embedder = get_embedder()
    chunks = db.execute(select(models.DocumentChunk).where(models.DocumentChunk.user_id == user_id)).scalars().all()
    notes = db.execute(select(models.Note).where(models.Note.user_id == user_id)).scalars().all()
    items = [(c, c.content) for c in chunks] + [(n, (n.title + " " + n.body)[:2000]) for n in notes]
    for i in range(0, len(items), BATCH):
        batch = items[i : i + BATCH]
        vectors = embedder.embed([text for _, text in batch])
        for (row, _), vec in zip(batch, vectors):
            row.embedding = vec
    db.commit()
    return {"chunks": len(chunks), "notes": len(notes), "embedding": embedder.identity}
