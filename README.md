<div align="center">

# ✦ NEXUS AI

**Your AI-powered personal workspace.** Chat, documents, notes, tasks and learning in one place.

Next.js 15 · TypeScript · Tailwind · shadcn/ui · FastAPI · SQLAlchemy · PostgreSQL + pgvector

</div>

---

NEXUS AI is a full-stack, self-hostable workspace. Every module is wired to a real REST API and database, and AI features go through a provider layer you can swap out. It ships with a **deterministic offline model**, so the whole app (RAG, summaries, quizzes, semantic search) works and is fully testable **with no API keys**. Set two environment variables to switch to OpenAI or any OpenAI-compatible endpoint.

## Features

| Module | What you can do |
| --- | --- |
| **AI Assistant** | Streaming chat over Server-Sent Events, persistent conversation history, auto-titles, rename and delete, stop generation, copy, per-chat **memory** toggle, and a **Docs** toggle that grounds answers in your uploaded files with clickable citations. |
| **Document Intelligence** | Drag-and-drop upload (PDF, TXT, MD, CSV, JSON). Text extraction cleans running headers and footers, sentence-aware chunking keeps overlap and page numbers, then chunks are embedded and summarized with key points. Q&A answers include **page-level citations**, and a chunk viewer highlights each source. |
| **Knowledge Vault** | Markdown notes with categories, tags and favorites, plus keyword search, **semantic search** (vector similarity) and automatic **related notes**. |
| **Productivity Manager** | Projects and tasks, a drag-and-drop **Kanban** board, priorities, due dates with overdue alerts, and reports (completion rate, by priority, daily and weekly charts). |
| **AI Learning Studio** | Generate **quizzes** and **flashcards** from any document or pasted text. Take and auto-grade quizzes, study flashcards with spaced-repetition ratings, follow day-by-day **study plans**, log sessions and track progress. |
| **Smart Dashboard** | Activity overview, 7-day productivity chart, pending tasks, recent documents, learning stats and personalized **AI insights**. |
| **Platform** | JWT auth, salted PBKDF2 password hashing, strict per-user data isolation, rate limiting, security headers, JSON logs with request IDs, dark and light themes, responsive layout. |

## Quick start

### Option A: Docker (PostgreSQL + pgvector)

```bash
git clone https://github.com/m3drjs/m3drjs.git nexus-ai && cd nexus-ai
cp .env.example .env
# set a strong SECRET_KEY:  python -c "import secrets;print(secrets.token_urlsafe(48))"
docker compose up --build
```

Open **http://localhost:3000**. API docs are at **http://localhost:8000/docs**.

### Option B: Local dev (SQLite, no services needed)

Requirements: Python 3.11+, Node 20+.

```bash
./scripts/dev.sh              # installs deps, migrates, runs API :8000 + web :3000
python scripts/seed_demo.py   # optional: demo@nexus.ai / demo-password with sample data
```

Or run each part yourself:

```bash
# backend
cd backend && pip install -r requirements.txt && alembic upgrade head
uvicorn app.main:app --reload --port 8000

# frontend (in another terminal)
cd frontend && npm install && npm run dev
```

The browser only calls the relative path `/api/v1`. Next.js proxies it to `BACKEND_URL` (default `http://localhost:8000`), so there are no CORS headaches in dev or behind a reverse proxy.

## Using a real LLM

```env
AI_PROVIDER=openai
EMBEDDING_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
# Any OpenAI-compatible server works (Ollama, vLLM, LM Studio, Groq, Together...):
# OPENAI_BASE_URL=http://localhost:11434/v1
```

> If you change the embedding provider, re-upload documents (and re-save notes) so every vector comes from the same model.

## Testing

```bash
./scripts/test.sh                                         # everything below
cd backend && python -m pytest                            # 32 API/service tests (SQLite + mock AI)
TEST_DATABASE_URL=postgresql://... USE_PGVECTOR=true python -m pytest   # same suite on Postgres
python tests/e2e/smoke_test.py --base http://localhost:3000             # live end-to-end checks
```

The test suite covers auth and JWTs, rate limiting, SSE streaming, PDF and TXT ingestion, RAG citations, semantic search, Kanban and reports, quiz grading, the dashboard, the OpenAI client (with a fake HTTP transport), and **cross-user data isolation for every module**. It has been verified on SQLite and on PostgreSQL 16 with pgvector.

CI (GitHub Actions) is defined in [`.github/ci/ci.yml`](.github/ci/ci.yml). See [.github/ci/README.md](.github/ci/README.md) for the one-line command that enables it.

## Project structure

```
├── backend/                FastAPI app
│   ├── app/
│   │   ├── ai/             provider interfaces, mock + OpenAI-compatible providers
│   │   ├── core/           security (hashing/JWT), deps, rate limiting, logging
│   │   ├── db/             SQLAlchemy models & session
│   │   ├── routers/        auth, conversations, documents, knowledge, productivity, learning, dashboard
│   │   ├── schemas/        Pydantic request/response models
│   │   └── services/       business logic (RAG, chunking, vector search, quizzes...)
│   ├── alembic/            migrations
│   └── tests/              pytest suite
├── frontend/               Next.js 15 App Router + Tailwind + shadcn-style UI
│   └── src/{app,components,lib}
├── docs/                   ARCHITECTURE · API · DATABASE · SECURITY · ROADMAP
├── scripts/                dev.sh · test.sh · seed_demo.py
├── tests/e2e/              end-to-end smoke test against a running stack
├── docker-compose.yml
└── .env.example
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md): components, request flows, the RAG pipeline, and the AI provider layer
- [API reference](docs/API.md): every endpoint (interactive docs live at `/docs`)
- [Database](docs/DATABASE.md): schema, relationships, migrations, pgvector
- [Security](docs/SECURITY.md): threat model and controls
- [Roadmap](docs/ROADMAP.md): the 10-phase plan and what's next
- [Contributing](CONTRIBUTING.md)

## License

[MIT](LICENSE)
