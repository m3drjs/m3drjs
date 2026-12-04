"""Document Intelligence: upload, list, read, ask (RAG), summarize, delete."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.config import settings
from app.core.deps import CurrentUser, DbSession
from app.db import models
from app.schemas.common import MessageResponse, paginate
from app.schemas.document import (
    AskRequest,
    AskResponse,
    DocumentDetail,
    DocumentOut,
    SummarizeResponse,
)
from app.services import document_service

router = APIRouter(prefix="/documents", tags=["document-intelligence"])

ALLOWED_CONTENT = {
    "application/pdf": ".pdf",
    "text/plain": ".txt",
    "text/markdown": ".md",
    "text/csv": ".csv",
    "application/json": ".json",
}
ALLOWED_EXT = {".pdf", ".txt", ".md", ".csv", ".json"}


@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    user: CurrentUser = None,
    db: DbSession = None,
):
    ext = "." + (file.filename or "").rsplit(".", 1)[-1].lower() if "." in (file.filename or "") else ""
    if ext not in ALLOWED_EXT:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type '{ext}'. Allowed: {sorted(ALLOWED_EXT)}",
        )
    raw = await file.read()
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(raw) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large (max {settings.MAX_UPLOAD_MB}MB)",
        )
    if not raw:
        raise HTTPException(status_code=422, detail="Empty file")

    doc = models.Document(
        user_id=user.id,
        filename=file.filename,
        original_name=file.filename or "upload",
        content_type=file.content_type or "application/octet-stream",
        size=len(raw),
        status="processing",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # Process synchronously (extraction, chunking, embedding, summarization).
    document_service.process_document(db, doc, raw)
    db.refresh(doc)
    return doc


@router.get("", response_model=list[DocumentOut])
def list_documents(page: int = 1, page_size: int = 20, user: CurrentUser = None, db: DbSession = None):
    rows, _ = document_service.list_documents(db, user.id, page, page_size)
    return rows


@router.get("/{document_id}", response_model=DocumentDetail)
def get_document(document_id: int, user: CurrentUser = None, db: DbSession = None):
    doc = document_service.get_document_or_404(db, document_id, user.id)
    return doc


@router.delete("/{document_id}", response_model=MessageResponse)
def delete_document(document_id: int, user: CurrentUser = None, db: DbSession = None):
    doc = document_service.get_document_or_404(db, document_id, user.id)
    db.delete(doc)
    db.commit()
    return MessageResponse(detail="Document deleted")


@router.post("/{document_id}/ask", response_model=AskResponse)
def ask_document(document_id: int, payload: AskRequest, user: CurrentUser = None, db: DbSession = None):
    doc = document_service.get_document_or_404(db, document_id, user.id)
    if doc.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Document is not ready (status={doc.status}).",
        )
    answer, citations = document_service.ask_question(
        db, doc, payload.question, payload.top_k
    )
    from app.ai.registry import get_llm

    return AskResponse(
        answer=answer,
        citations=[
            {"chunk_id": c["chunk_id"], "page": c["page"], "snippet": c["snippet"]}
            for c in citations
        ],
        model=get_llm().model,
    )


@router.get("/{document_id}/summary", response_model=SummarizeResponse)
def get_summary(document_id: int, user: CurrentUser = None, db: DbSession = None):
    doc = document_service.get_document_or_404(db, document_id, user.id)
    summary = doc.summary or {}
    return SummarizeResponse(
        summary=summary.get("summary", ""),
        key_points=summary.get("key_points", []),
    )
