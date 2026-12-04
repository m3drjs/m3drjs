"""Document Intelligence schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    original_name: str
    content_type: str
    size: int
    status: str
    error: str | None = None
    language: str | None = None
    page_count: int
    char_count: int
    summary: dict = {}
    created_at: datetime
    updated_at: datetime


class DocumentChunkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    index: int
    content: str
    page_start: int | None = None
    page_end: int | None = None
    meta: dict = {}


class DocumentDetail(DocumentOut):
    chunks: list[DocumentChunkOut] = []


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=5000)
    top_k: int = Field(default=5, ge=1, le=20)


class Citation(BaseModel):
    chunk_id: int
    page: int | None = None
    snippet: str


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation] = []
    model: str


class SummarizeResponse(BaseModel):
    summary: str
    key_points: list[str] = []
