"""System endpoints: active AI configuration and embedding maintenance."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.ai.registry import describe
from app.core.deps import CurrentUser, DbSession, rate_limit_dependency
from app.services import reindex_service

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/ai")
def ai_status(user: CurrentUser = None, db: DbSession = None):
    """Active LLM + embedding providers/models (never secrets), plus whether the
    current user's stored vectors match the active embedding model."""
    info = describe()
    if info["embeddings"]["ok"]:
        info["embeddings"]["index"] = reindex_service.embedding_status(db, user.id)
    return info


@router.post("/reindex")
def reindex(user: CurrentUser = None, db: DbSession = None, _rl=Depends(rate_limit_dependency)):
    """Re-embed all of the current user's document chunks and notes."""
    return reindex_service.reindex_user(db, user.id)
