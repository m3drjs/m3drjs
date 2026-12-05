"""Vector similarity search.

Embeddings are stored portably as JSON arrays, which works on any database.

* Default: cosine similarity is computed in Python, so it runs anywhere (SQLite, tests).
* ``USE_PGVECTOR=true`` on PostgreSQL: similarity runs **inside the database**
  with pgvector's ``<=>`` cosine-distance operator (``embedding::text::vector``),
  so only the top-k rows come back to the app.
"""
from __future__ import annotations

import math

from sqlalchemy import Text, bindparam, cast, func, select
from sqlalchemy.types import UserDefinedType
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
    if settings.USE_PGVECTOR and not settings.is_sqlite:
        return _search_pgvector(model_cls, db, user_id, query_vector, k, threshold, filters)
    stmt = select(model_cls).where(
        model_cls.user_id == user_id, model_cls.embedding.isnot(None)
    )
    for f in filters or []:
        stmt = stmt.where(f)
    rows = db.execute(stmt).scalars().all()
    scored = []
    for row in rows:
        emb = row.embedding
        if not emb or len(emb) != len(query_vector):
            continue  # missing, or produced by a different embedding model (needs re-index)
        score = cosine_similarity(query_vector, emb)
        if score >= threshold:
            scored.append((score, row))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:k]


class _Vector(UserDefinedType):
    """Minimal pgvector type for CAST(... AS vector) expressions."""

    cache_ok = True

    def get_col_spec(self, **kw) -> str:
        return "vector"


def _search_pgvector(model_cls, db: Session, user_id, query_vector, k, threshold, filters):
    """Server-side cosine search with pgvector (``<=>`` = cosine distance)."""
    qv = "[" + ",".join(f"{x:.7f}" for x in query_vector) + "]"
    emb = cast(cast(model_cls.embedding, Text), _Vector())
    distance = emb.op("<=>")(cast(bindparam("qv", qv, type_=Text), _Vector()))
    stmt = (
        select(model_cls, (1 - distance).label("score"))
        .where(
            model_cls.user_id == user_id,
            model_cls.embedding.isnot(None),
            # Skip vectors from a different embedding model (different size) instead of erroring.
            func.vector_dims(emb) == len(query_vector),
        )
        .order_by(distance)
        .limit(k)
    )
    for f in filters or []:
        stmt = stmt.where(f)
    rows = db.execute(stmt).all()
    return [(float(score), row) for row, score in rows if score is not None and score >= threshold]
