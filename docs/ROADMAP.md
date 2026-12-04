# Roadmap

## Delivered: the 10-phase build plan

| Phase | Scope | Status |
| --- | --- | --- |
| 1 | Project setup and design system: monorepo, dark-first tokens, shadcn-style UI kit | ✅ |
| 2 | Landing page and dashboard: marketing landing page, smart dashboard with charts and insights | ✅ |
| 3 | Authentication and database: register, login, JWT, PBKDF2, SQLAlchemy models, Alembic | ✅ |
| 4 | AI assistant: SSE streaming, history, memory, rename and delete, stop, Markdown | ✅ |
| 5 | Document intelligence and RAG: upload, clean, chunk, embed, summarize, cited Q&A | ✅ |
| 6 | Knowledge vault: notes, tags, categories, favorites, semantic search, related notes | ✅ |
| 7 | Productivity manager: projects, drag-and-drop Kanban, due dates, reports | ✅ |
| 8 | Learning studio: quizzes with grading, flashcards with SRS ratings, study plans, progress | ✅ |
| 9 | Security, testing, optimization: per-user isolation tests, rate limiting, headers, 32 pytest tests, E2E smoke test, Postgres verification | ✅ |
| 10 | Deployment and docs: Docker Compose with pgvector, CI workflow, documentation | ✅ |

## Next up

### Near term
- [ ] Background ingestion queue (RQ or Celery) with live progress for large PDFs
- [ ] HttpOnly cookie sessions, refresh tokens and a token denylist
- [ ] Redis-backed rate limiter for multi-instance deployments
- [ ] LLM-generated quizzes and flashcards when a real provider is configured (the mock uses deterministic cloze generation)
- [ ] Conversation search and archive view
- [ ] Notes ↔ documents linking, and "save answer to vault"

### Mid term
- [ ] Native `vector(N)` columns with HNSW indexes for large corpora
- [ ] OCR for scanned PDFs, plus DOCX and HTML ingestion
- [ ] More providers (Anthropic, Gemini, local sentence-transformers embeddings)
- [ ] Calendar view and recurring tasks for the productivity module
- [ ] Spaced-repetition scheduling (due dates per card) from the stored `ease`

### Long term
- [ ] Shared workspaces and role-based permissions
- [ ] Browser extension for capturing web clippings into the vault
- [ ] Mobile-optimized PWA with offline notes
