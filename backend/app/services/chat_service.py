"""AI Assistant: conversation & streaming chat logic."""
from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.base import Message, ProviderError
from app.ai.registry import get_llm
from app.db import models
from app.services import ai_generation


def create_conversation(db: Session, user: models.User, title: str | None, model: str | None, system_prompt: str | None) -> models.Conversation:
    conv = models.Conversation(
        user_id=user.id,
        title=title or "New conversation",
        model=model or _active_model(),
        system_prompt=system_prompt,
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


def _active_model() -> str:
    try:
        return get_llm().model
    except ProviderError:
        return "unconfigured"


def list_conversations(db: Session, user_id: int, page: int, page_size: int):
    total = db.scalar(
        select(func.count(models.Conversation.id)).where(
            models.Conversation.user_id == user_id
        )
    )
    rows = (
        db.execute(
            select(models.Conversation)
            .where(models.Conversation.user_id == user_id)
            .order_by(models.Conversation.updated_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return rows, total


def get_conversation_or_404(db: Session, conv_id: int, user_id: int) -> models.Conversation:
    conv = db.get(models.Conversation, conv_id)
    if conv is None or conv.user_id != user_id:
        from fastapi import HTTPException, status

        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    return conv


MEMORY_WINDOW = 20


def _build_history(conv: models.Conversation, use_memory: bool) -> list[Message]:
    """System prompt + (optionally) the last N turns as conversational memory."""
    messages: list[Message] = []
    if conv.system_prompt:
        messages.append(Message(role="system", content=conv.system_prompt))
    if use_memory:
        for m in conv.messages[-MEMORY_WINDOW:]:
            messages.append(Message(role=m.role, content=m.content))
    return messages


def _auto_title(text: str) -> str:
    words = text.strip().split()
    title = " ".join(words[:8])
    return (title[:60] + "…") if len(title) > 60 else (title or "New conversation")


def _document_context(db: Session, user_id: int, query: str, k: int = 4):
    from app.ai.registry import get_embedder
    from app.services.vector_store import search as vector_search

    qv = get_embedder().embed([query])[0]
    results = vector_search(
        models.DocumentChunk, db, user_id=user_id, query_vector=qv, k=k, threshold=0.03
    )
    blocks = [f"{c.document.original_name} (page {c.page_start or '?'})\n{c.content}" for _, c in results]
    citations = [
        {
            "chunk_id": c.id,
            "document_id": c.document_id,
            "document": c.document.original_name,
            "page": c.page_start,
            "snippet": c.content[:240],
            "score": round(s, 3),
        }
        for s, c in results
    ]
    return blocks, citations


def generate_reply(
    db: Session,
    conv: models.Conversation,
    user_text: str,
    use_memory: bool = True,
    use_documents: bool = False,
) -> Iterator[tuple[str, list[dict]]]:
    """Persist the user message, stream the assistant reply, then persist it.

    Yields (text_chunk, citations) tuples. Citations are attached to the final
    chunk (empty list for intermediate chunks).
    """
    # Build history BEFORE persisting the new message (avoids duplication).
    history = _build_history(conv, use_memory)
    history.append(Message(role="user", content=user_text))

    citations: list[dict] = []
    if use_documents:
        blocks, citations = _document_context(db, conv.user_id, user_text)
        if blocks:
            history.insert(0, Message(role="system", content=ai_generation.rag_system_prompt(blocks)))

    if not conv.messages and conv.title in ("", "New conversation"):
        conv.title = _auto_title(user_text)
    user_msg = models.Message(
        conversation_id=conv.id, role="user", content=user_text, tokens=len(user_text.split())
    )
    db.add(user_msg)
    db.commit()

    llm = get_llm()
    buffer = ""
    for chunk in llm.stream(history):
        buffer += chunk
        yield chunk, []

    # Persist assistant message.
    assistant_msg = models.Message(
        conversation_id=conv.id,
        role="assistant",
        content=buffer,
        tokens=len(buffer.split()),
        meta={"model": llm.model, "provider": llm.name, "citations": citations},
    )
    db.add(assistant_msg)
    from datetime import datetime, timezone

    conv.updated_at = datetime.now(timezone.utc)
    db.commit()

    # Send final chunk with citations so the client can render them.
    yield "", citations
