"""AI Assistant: conversations, messages, streaming chat."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from app.ai.base import ProviderError
from app.core.logging import get_logger
from app.core.deps import CurrentUser, DbSession, rate_limit_dependency
from app.db import models
from app.schemas.common import MessageResponse
from app.schemas.conversation import (
    ChatRequest,
    ConversationCreate,
    ConversationDetail,
    ConversationOut,
    ConversationUpdate,
)
from app.services import chat_service

logger = get_logger("nexus.chat")
router = APIRouter(prefix="/conversations", tags=["ai-assistant"])


def _out(conv: models.Conversation) -> dict:
    return {
        "id": conv.id,
        "title": conv.title,
        "model": conv.model,
        "system_prompt": conv.system_prompt,
        "is_archived": conv.is_archived,
        "created_at": conv.created_at,
        "updated_at": conv.updated_at,
        "message_count": len(conv.messages),
    }


@router.get("", response_model=list[ConversationOut])
def list_conversations(page: int = 1, page_size: int = 20, user: CurrentUser = None, db: DbSession = None):
    rows, _ = chat_service.list_conversations(db, user.id, page, page_size)
    return [_out(c) for c in rows]


@router.post("", response_model=ConversationDetail, status_code=status.HTTP_201_CREATED)
def create_conversation(payload: ConversationCreate, user: CurrentUser = None, db: DbSession = None):
    conv = chat_service.create_conversation(
        db, user, payload.title, payload.model, payload.system_prompt
    )
    return {**_out(conv), "messages": []}


@router.get("/{conversation_id}", response_model=ConversationDetail)
def get_conversation(conversation_id: int, user: CurrentUser = None, db: DbSession = None):
    conv = chat_service.get_conversation_or_404(db, conversation_id, user.id)
    return {
        **_out(conv),
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "tokens": m.tokens,
                "meta": m.meta,
                "created_at": m.created_at,
            }
            for m in conv.messages
        ],
    }


@router.patch("/{conversation_id}", response_model=ConversationOut)
def update_conversation(conversation_id: int, payload: ConversationUpdate, user: CurrentUser = None, db: DbSession = None):
    conv = chat_service.get_conversation_or_404(db, conversation_id, user.id)
    if payload.title is not None:
        conv.title = payload.title
    if payload.is_archived is not None:
        conv.is_archived = payload.is_archived
    if payload.system_prompt is not None:
        conv.system_prompt = payload.system_prompt
    db.commit()
    db.refresh(conv)
    return _out(conv)


@router.delete("/{conversation_id}", response_model=MessageResponse)
def delete_conversation(conversation_id: int, user: CurrentUser = None, db: DbSession = None):
    conv = chat_service.get_conversation_or_404(db, conversation_id, user.id)
    db.delete(conv)
    db.commit()
    return MessageResponse(detail="Conversation deleted")


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload)}\n\n"


@router.post("/{conversation_id}/messages/stream")
def stream_message(
    conversation_id: int,
    payload: ChatRequest,
    user: CurrentUser = None,
    db: DbSession = None,
    _rl=Depends(rate_limit_dependency),
):
    conv = chat_service.get_conversation_or_404(db, conversation_id, user.id)

    def event_gen():
        try:
            for chunk, citations in chat_service.generate_reply(
                db, conv, payload.message, payload.use_memory, payload.use_documents
            ):
                if chunk:
                    yield _sse({"type": "token", "content": chunk})
                if citations:
                    yield _sse({"type": "citations", "citations": citations})
        except ProviderError as e:
            # Headers are already sent, so report failures in-band.
            db.rollback()
            logger.warning("AI provider error during chat stream: %s", e)
            yield _sse({"type": "error", "message": f"AI provider error: {e}"})
            return
        except Exception:  # pragma: no cover - defensive
            db.rollback()
            logger.exception("chat stream failed")
            yield _sse({"type": "error", "message": "The assistant failed to respond. Please try again."})
            return
        last = db.execute(
            select(models.Message)
            .where(models.Message.conversation_id == conv.id, models.Message.role == "assistant")
            .order_by(models.Message.id.desc())
        ).scalar()
        yield _sse(
            {
                "type": "done",
                "conversation_id": conv.id,
                "message_id": last.id if last else None,
            }
        )

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@router.post("/{conversation_id}/messages", response_model=dict)
def send_message(conversation_id: int, payload: ChatRequest, user: CurrentUser = None, db: DbSession = None):
    """Non-streaming variant (used by tests and simple clients)."""
    conv = chat_service.get_conversation_or_404(db, conversation_id, user.id)
    full = ""
    citations: list[dict] = []
    for chunk, cites in chat_service.generate_reply(
        db, conv, payload.message, payload.use_memory, payload.use_documents
    ):
        full += chunk
        if cites:
            citations = cites
    last = db.execute(
        select(models.Message)
        .where(models.Message.conversation_id == conv.id, models.Message.role == "assistant")
        .order_by(models.Message.id.desc())
    ).scalar()
    return {"content": full.strip(), "message_id": last.id if last else None, "citations": citations}
