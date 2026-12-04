#!/usr/bin/env python3
"""Populate a running NEXUS AI instance with a demo account and sample data.

Usage:  python scripts/seed_demo.py [--base http://localhost:8000/api/v1]
Uses only the public REST API (stdlib only, no extra dependencies).
"""
from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.request
import uuid
from datetime import date, timedelta

EMAIL, PASSWORD = "demo@nexus.ai", "demo-password"

SAMPLE_DOC = """Retrieval-Augmented Generation (RAG) combines a retriever with a language model.
The retriever searches a vector index of document chunks using embeddings.
Relevant chunks are inserted into the prompt as context for the model.
This grounds answers in source material and reduces hallucinations.
Chunking strategy matters: overlapping windows preserve context across boundaries.
Citations let users verify which page or passage an answer came from.
Embeddings map text to vectors so that semantically similar passages are close together.
pgvector adds efficient vector similarity search to PostgreSQL databases.
"""


def call(base: str, method: str, path: str, token: str | None = None, body=None, raw: bytes | None = None, ctype="application/json"):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(base + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", ctype)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read() or b"null")


def upload(base: str, token: str, name: str, content: bytes):
    boundary = uuid.uuid4().hex
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\n"
        f"Content-Type: text/plain\r\n\r\n"
    ).encode() + content + f"\r\n--{boundary}--\r\n".encode()
    return call(base, "POST", "/documents", token, raw=body, ctype=f"multipart/form-data; boundary={boundary}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000/api/v1")
    base = ap.parse_args().base.rstrip("/")

    try:
        call(base, "POST", "/auth/register", body={"email": EMAIL, "password": PASSWORD, "full_name": "Demo User"})
    except urllib.error.HTTPError as e:
        if e.code != 409:
            raise
        print("Demo user exists — adding sample data anyway.")
    tok = call(base, "POST", "/auth/login", body={"email": EMAIL, "password": PASSWORD})["access_token"]

    doc = upload(base, tok, "rag-primer.txt", SAMPLE_DOC.encode())
    print(f"✓ document #{doc['id']} ({doc['status']})")

    cat = call(base, "POST", "/knowledge/categories", tok, {"name": "AI", "color": "#8b5cf6"})
    for title, text, tags in [
        ("Vector databases", "pgvector, embeddings and cosine similarity for semantic search.", ["ai", "databases"]),
        ("Prompt engineering", "Give the model clear instructions, context and examples.", ["ai", "llm"]),
        ("Weekly review", "Every Friday: clear inbox, review goals, plan next week.", ["productivity"]),
    ]:
        try:
            call(base, "POST", "/knowledge/notes", tok, {"title": title, "body": text, "tags": tags, "category_id": cat["id"]})
        except urllib.error.HTTPError:
            pass
    print("✓ notes")

    proj = call(base, "POST", "/productivity/projects", tok, {"name": "NEXUS launch", "color": "#3b82f6"})
    today = date.today()
    for title, status, prio, due in [
        ("Write documentation", "done", "high", today - timedelta(days=1)),
        ("Record demo video", "in_progress", "medium", today + timedelta(days=2)),
        ("Publish release", "todo", "high", today + timedelta(days=5)),
        ("Collect feedback", "todo", "low", None),
    ]:
        call(base, "POST", "/productivity/tasks", tok, {
            "title": title, "status": status, "priority": prio, "project_id": proj["id"],
            "due_date": due.isoformat() if due else None,
        })
    print("✓ tasks")

    call(base, "POST", "/learning/quizzes", tok, {"title": "RAG basics", "document_id": doc["id"], "num_questions": 4})
    call(base, "POST", "/learning/flashcards/generate", tok, {"document_id": doc["id"], "count": 5})
    call(base, "POST", "/learning/study-plans", tok, {"title": "Learn RAG in a week", "goal": "Build a RAG app", "days": 7})
    print("✓ learning content")
    print(f"\nDone. Sign in with {EMAIL} / {PASSWORD}")


if __name__ == "__main__":
    main()
