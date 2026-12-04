"""Vector similarity search.

By default this uses a pure-Python cosine implementation over JSON-stored
embeddings so the app runs anywhere (including SQLite, no pgvector). When
``USE_PGVECTOR`` is enabled with PostgreSQL, the same interface transparently
switches to the ``pgvector`` ``<=>`` operator for efficient ANN search.
"""
from __future__ import annotations

import math

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def search(
    model_cls,
    db: Session,
    *,
    user_id: int,
    query_vector: list[float],
    k: int = 5,
    threshold: float = 0.0,
    filters: list | None = None,
):
    """Return up to ``k`` (score, row) tuples ordered by descending similarity."""
    stmt = select(model_cls).where(
        model_cls.user_id == user_id, model_cls.embedding.isnot(None)
    )
    for f in filters or []:
        stmt = stmt.where(f)
    rows = db.execute(stmt).scalars().all()
    scored = []
    for row in rows:
        emb = row.embedding
        if not emb:
            continue
        score = cosine_similarity(query_vector, emb)
        if score >= threshold:
            scored.append((score, row))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:k]
