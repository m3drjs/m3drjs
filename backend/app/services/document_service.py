"""Document Intelligence: extraction, chunking, embedding, RAG, summarization."""
from __future__ import annotations

import io
import re
from datetime import datetime, timezone

from fastapi import HTTPException, status
from pypdf import PdfReader
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.registry import get_embedder, get_llm
from app.ai.base import Message
from app.db import models
from app.services.vector_store import search as vector_search

MAX_CHUNK_CHARS = 1200
OVERLAP_CHARS = 200


# --------------------------- extraction ----------------------------------
def extract_pages(filename: str, raw: bytes) -> list[str]:
    """Return the text of each page. PDFs are split by page; text files = 1 page."""
    if filename.lower().endswith(".pdf"):
        try:
            reader = PdfReader(io.BytesIO(raw))
        except Exception as e:
            raise HTTPException(
                status_code=422,
                detail=f"Could not read PDF: {e}",
            )
        pages = []
        for page in reader.pages:
            try:
                pages.append(page.extract_text() or "")
            except Exception:  # pragma: no cover - damaged page
                pages.append("")
        return clean_pages(pages)
    return clean_pages([raw.decode("utf-8", errors="replace")])


_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u2022\u25cf\u25aa\uf0b7]")
_PAGE_NUM = re.compile(r"\d+")


def clean_pages(pages: list[str]) -> list[str]:
    """Normalize PDF text: strip bullet glyphs/control chars, remove running
    headers/footers that repeat on most pages, and re-join wrapped lines."""
    split = [[_CTRL.sub(" ", ln).strip() for ln in pg.splitlines()] for pg in pages]
    # Running headers/footers: same line (ignoring digits) on >= 60% of pages.
    if len(split) >= 3:
        from collections import Counter

        counts = Counter(
            key for lines in split for key in {_PAGE_NUM.sub("#", ln) for ln in lines if ln}
        )
        repeated = {k for k, c in counts.items() if c >= 0.6 * len(split)}
        split = [[ln for ln in lines if _PAGE_NUM.sub("#", ln) not in repeated] for lines in split]

    cleaned: list[str] = []
    for lines in split:
        out: list[str] = []
        for ln in lines:
            ln = " ".join(ln.split())
            if not ln:
                if out and out[-1] != "":
                    out.append("")
                continue
            # Merge soft-wrapped continuation lines into the previous line.
            if out and out[-1] and not re.search(r"[.!?:;]$", out[-1]) and ln[0].islower():
                out[-1] = f"{out[-1]} {ln}"
            else:
                out.append(ln)
        cleaned.append("\n".join(out).strip())
    return cleaned


def extract_text(filename: str, raw: bytes) -> tuple[str, int]:
    pages = extract_pages(filename, raw)
    return "\n".join(pages), len(pages)


# --------------------------- chunking -------------------------------------
_SENT_SPLIT = re.compile(r"(?<=[^\d\s][.!?])[ \t]+|\n+")


def chunk_pages(
    pages: list[str], max_chars: int = MAX_CHUNK_CHARS, overlap: int = OVERLAP_CHARS
) -> list[tuple[str, int, int]]:
    """Sentence-aware chunking with overlap. Returns (text, page_start, page_end)."""
    units: list[tuple[str, int]] = []
    for page_no, text in enumerate(pages, start=1):
        for sent in _SENT_SPLIT.split(text):
            sent = " ".join(sent.split())
            if not sent:
                continue
            # Hard-split very long "sentences" (tables, minified text).
            while len(sent) > max_chars:
                units.append((sent[:max_chars], page_no))
                sent = sent[max_chars:]
            units.append((sent, page_no))

    chunks: list[tuple[str, int, int]] = []
    cur: list[tuple[str, int]] = []
    cur_len = 0
    for unit in units:
        if cur and cur_len + len(unit[0]) + 1 > max_chars:
            chunks.append(("\n".join(u[0] for u in cur), cur[0][1], cur[-1][1]))
            # Carry trailing sentences forward as overlap.
            carry: list[tuple[str, int]] = []
            carry_len = 0
            for u in reversed(cur):
                if carry_len + len(u[0]) > overlap:
                    break
                carry.insert(0, u)
                carry_len += len(u[0]) + 1
            cur, cur_len = carry, carry_len
        cur.append(unit)
        cur_len += len(unit[0]) + 1
    if cur:
        chunks.append(("\n".join(u[0] for u in cur), cur[0][1], cur[-1][1]))
    return chunks


def chunk_text(text: str, max_chars: int = MAX_CHUNK_CHARS, overlap: int = OVERLAP_CHARS):
    return chunk_pages([text], max_chars, overlap)


# --------------------------- processing -----------------------------------
def process_document(db: Session, doc: models.Document, raw: bytes) -> None:
    """Full pipeline: extract -> chunk -> embed -> summarize."""
    try:
        pages = extract_pages(doc.original_name, raw)
        text = "\n".join(pages)
        db_doc = db.get(models.Document, doc.id)
        if db_doc is None:
            return
        db_doc.page_count = len(pages)
        db_doc.char_count = len(text)
        if not text.strip():
            db_doc.status = "failed"
            db_doc.error = "No extractable text found (scanned PDFs need OCR)."
            db.commit()
            return
        db.flush()

        chunks = chunk_pages(pages)
        embedder = get_embedder()
        vectors = embedder.embed([c[0] for c in chunks]) if chunks else []
        for i, (content, ps, pe) in enumerate(chunks):
            chunk = models.DocumentChunk(
                document_id=db_doc.id,
                user_id=db_doc.user_id,
                index=i,
                content=content,
                page_start=ps,
                page_end=pe,
                embedding=vectors[i],
                meta={},
            )
            db.add(chunk)

        # Generate a summary with the configured LLM.
        summary, key_points = _summarize(text)
        db_doc.summary = {
            "summary": summary,
            "key_points": key_points,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "chunk_count": len(chunks),
        }
        db_doc.status = "ready"
        db.commit()
    except Exception as e:
        db.rollback()
        db_doc = db.get(models.Document, doc.id)
        if db_doc:
            db_doc.status = "failed"
            db_doc.error = str(e)[:500]
            db.commit()


def _summarize(text: str) -> tuple[str, list[str]]:
    llm = get_llm()
    prompt = (
        "You are a document summarizer. Produce a concise 3-5 sentence summary "
        "followed by 5 key bullet points. Use the format:\n"
        "SUMMARY:\n<summary>\nKEY_POINTS:\n- point 1\n- point 2 ...\n\n"
        f"DOCUMENT:\n{text[:6000]}"
    )
    out = llm.complete([Message(role="user", content=prompt)])
    summary = ""
    key_points: list[str] = []
    if "KEY_POINTS:" in out:
        s, k = out.split("KEY_POINTS:", 1)
        summary = s.replace("SUMMARY:", "").strip()
        key_points = [
            line.strip("- ").strip()
            for line in k.strip().splitlines()
            if line.strip()
        ]
    else:
        summary = out.strip()
    return summary, key_points[:8]


# --------------------------- retrieval / RAG ------------------------------
def ask_question(db: Session, doc: models.Document, question: str, top_k: int = 5):
    """RAG answer with citations for a single document."""
    query_vec = get_embedder().embed([question])[0]
    results = vector_search(
        models.DocumentChunk,
        db,
        user_id=doc.user_id,
        query_vector=query_vec,
        k=top_k,
        filters=[models.DocumentChunk.document_id == doc.id],
    )
    context = "\n\n".join(f"[Chunk {c.index}] (p.{c.page_start})\n{c.content}" for _, c in results)

    llm = get_llm()
    system = (
        "You are a helpful assistant that answers questions strictly using the "
        "provided document context. Cite the chunk/page when possible.\n\n"
        f"CONTEXT:\n{context}"
    )
    answer = llm.complete(
        [
            Message(role="system", content=system),
            Message(role="user", content=question),
        ]
    )
    citations = [
        {
            "chunk_id": c.id,
            "page": c.page_start,
            "snippet": c.content[:240],
        }
        for _, c in results
    ]
    return answer, citations


def list_documents(db: Session, user_id: int, page: int, page_size: int):
    total = db.scalar(
        select(func.count(models.Document.id)).where(models.Document.user_id == user_id)
    )
    rows = (
        db.execute(
            select(models.Document)
            .where(models.Document.user_id == user_id)
            .order_by(models.Document.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return rows, total


def get_document_or_404(db: Session, doc_id: int, user_id: int) -> models.Document:
    doc = db.get(models.Document, doc_id)
    if doc is None or doc.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return doc
