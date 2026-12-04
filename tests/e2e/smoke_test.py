#!/usr/bin/env python3
"""End-to-end smoke test against a RUNNING stack (through the frontend proxy).

    python tests/e2e/smoke_test.py --base http://localhost:3000

Exercises every module over real HTTP, including SSE streaming. Uses a random
user so it can run repeatedly. Exit code 0 = pass.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
import uuid

sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__file__), "..", "..", "scripts"))
from seed_demo import SAMPLE_DOC, call, upload  # noqa: E402


def stream(base: str, path: str, token: str, body: dict) -> list[dict]:
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {token}")
    events = []
    with urllib.request.urlopen(req) as r:
        assert r.headers["Content-Type"].startswith("text/event-stream")
        for line in r:
            line = line.decode().strip()
            if line.startswith("data:"):
                events.append(json.loads(line[5:]))
    return events


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:3000")
    root = ap.parse_args().base.rstrip("/")
    base = root + "/api/v1"
    checks = 0

    def ok(cond: bool, label: str):
        nonlocal checks
        if not cond:
            print(f"✗ {label}")
            sys.exit(1)
        checks += 1
        print(f"✓ {label}")

    health = json.loads(urllib.request.urlopen(root + "/health").read())
    ok(health["status"] == "ok", f"health ({health['ai_provider']} provider)")

    email = f"smoke-{uuid.uuid4().hex[:8]}@example.com"
    call(base, "POST", "/auth/register", body={"email": email, "password": "smoke-password", "full_name": "Smoke"})
    tok = call(base, "POST", "/auth/login", body={"email": email, "password": "smoke-password"})["access_token"]
    ok(call(base, "GET", "/auth/me", tok)["email"] == email, "register + login + /me")

    doc = upload(base, tok, "rag.txt", SAMPLE_DOC.encode())
    ok(doc["status"] == "ready" and doc["summary"]["summary"], "document upload, chunk, embed, summarize")
    ans = call(base, "POST", f"/documents/{doc['id']}/ask", tok, {"question": "What does pgvector add?"})
    ok("postgresql" in ans["answer"].lower() and ans["citations"], "document Q&A with citations")

    conv = call(base, "POST", "/conversations", tok, {})
    events = stream(base, f"/conversations/{conv['id']}/messages/stream", tok, {"message": "What are embeddings?", "use_documents": True})
    tokens = "".join(e["content"] for e in events if e["type"] == "token")
    ok(len(events) > 5 and events[-1]["type"] == "done", f"SSE streaming ({len(events)} events)")
    ok(any(e["type"] == "citations" for e in events) and "vector" in tokens.lower(), "chat grounded in documents")

    call(base, "POST", "/knowledge/notes", tok, {"title": "Cooking", "body": "Pasta, tomatoes, garlic and basil."})
    call(base, "POST", "/knowledge/notes", tok, {"title": "Databases", "body": "Postgres indexes and query planning."})
    res = call(base, "GET", "/knowledge/notes/search?q=garlic%20pasta", tok)
    ok(res[0]["title"] == "Cooking", "semantic note search")

    t = call(base, "POST", "/productivity/tasks", tok, {"title": "Ship it", "priority": "high"})
    call(base, "PATCH", f"/productivity/tasks/{t['id']}", tok, {"status": "done"})
    ok(call(base, "GET", "/productivity/report", tok)["completion_rate"] == 1.0, "tasks + report")

    quiz = call(base, "POST", "/learning/quizzes", tok, {"title": "Q", "document_id": doc["id"], "num_questions": 3})
    res = call(base, "POST", f"/learning/quizzes/{quiz['id']}/submit", tok, {"answers": [q["answer_index"] for q in quiz["questions"]]})
    ok(res["score"] == 1.0, "quiz generation + grading")

    dash = call(base, "GET", "/dashboard", tok)
    ok(dash["counts"]["documents"] == 1 and dash["counts"]["tasks_done"] == 1, "dashboard aggregation")

    print(f"\n✅ {checks} end-to-end checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
