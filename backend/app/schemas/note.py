"""Knowledge Vault schemas."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    color: str = "#8b5cf6"


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    color: str
    created_at: datetime


class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    body: str = ""
    category_id: int | None = None
    tags: list[str] = []
    is_favorite: bool = False


class NoteUpdate(BaseModel):
    title: str | None = None
    body: str | None = None
    category_id: int | None = None
    tags: list[str] | None = None
    is_favorite: bool | None = None


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    body: str
    category_id: int | None = None
    is_favorite: bool
    meta: dict = {}
    created_at: datetime
    updated_at: datetime
    tags: list[str] = []
    category_name: str | None = None


class RelatedNote(BaseModel):
    id: int
    title: str
    score: float
