<div align="center">

# ✦ NEXUS AI

**Your AI-powered personal workspace.** Chat, documents, notes, tasks and learning in one place.

Next.js 15 · TypeScript · Tailwind · shadcn/ui · FastAPI · SQLAlchemy · PostgreSQL + pgvector

</div>

---

NEXUS AI is a full-stack, self-hostable workspace. Every module is wired to a real REST API and database, and AI features go through a provider layer you can swap out. It ships with a **deterministic offline model**, so the whole app (RAG, summaries, quizzes, semantic search) works and is fully testable **with no API keys**. Set a couple of environment variables to switch to **OpenAI** (or any OpenAI-compatible endpoint), **Anthropic Claude**, **Google Gemini** or local **Ollama** models. A real model then writes the quizzes, flashcards, study plans and document summaries itself.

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

Requirements: Python 3.11+, Node 20+, and bash (on Windows use WSL or Git Bash).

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

Pick a chat provider (`AI_PROVIDER`) and an embedding provider (`EMBEDDING_PROVIDER`) in `.env`. They can differ, e.g. Claude for chat with Gemini embeddings. Every variable is listed in [`.env.example`](.env.example).

| Provider | `.env` | Chat | Embeddings |
| --- | --- | --- | --- |
| Offline mock (default) | `AI_PROVIDER=mock` | extractive | hashed bag-of-words |
| OpenAI / compatible | `AI_PROVIDER=openai` · `OPENAI_API_KEY=sk-…` · `OPENAI_MODEL=gpt-4o-mini` | ✅ | ✅ `text-embedding-3-small` |
| Anthropic Claude | `AI_PROVIDER=anthropic` · `ANTHROPIC_API_KEY=sk-ant-…` · `ANTHROPIC_MODEL=claude-haiku-4-5` | ✅ | ❌ (pair with another) |
| Google Gemini | `AI_PROVIDER=gemini` · `GEMINI_API_KEY=…` · `GEMINI_MODEL=gemini-2.5-flash` | ✅ | ✅ `gemini-embedding-001` |
| Ollama (local, free) | `AI_PROVIDER=ollama` · `OLLAMA_MODEL=llama3.2` | ✅ | ✅ `nomic-embed-text` |

```env
# Example: Claude for chat + Gemini for embeddings
AI_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
EMBEDDING_PROVIDER=gemini
GEMINI_API_KEY=...

# Example: fully local with Ollama  (ollama pull llama3.2 && ollama pull nomic-embed-text)
AI_PROVIDER=ollama
EMBEDDING_PROVIDER=ollama

# OpenAI-compatible servers (Groq, OpenRouter, Together, vLLM, LM Studio...) use the openai provider:
# AI_PROVIDER=openai  OPENAI_BASE_URL=https://api.groq.com/openai/v1  OPENAI_MODEL=llama-3.3-70b-versatile
```

**What changes with a real model:**
- **Quizzes.** Concept questions with plausible distractors and explanations. Options are shuffled, so the answer isn't always "A".
- **Flashcards.** Atomic question/answer cards.
- **Study plans.** Day-by-day focus, time budget and concrete tasks, optionally tailored to one of your documents.
- **Summaries.** Long documents are summarized map-reduce style, so the whole file is covered, not only the first pages.
- **Chat.** Answers are generative and cite numbered sources (`[1]`, `[2]`).

Model output is parsed as JSON and validated (4 distinct options, a valid answer index, the right number of days…). Invalid output is retried once, with the error fed back to the model. If it is still invalid, or the provider is unreachable, NEXUS falls back to the built-in rule-based generators, so features never break. Every item shows a badge with the model that wrote it, or "rule-based".

**Settings → AI & system** shows the active models. It also reports configuration errors (e.g. a missing API key) and, after you change the embedding model, how many stored vectors are outdated, with a **Re-index** button. Provider failures surface as clear messages: an in-chat error, or HTTP 502 with the reason.

## Testing

```bash
./scripts/test.sh                                         # everything below
cd backend && python -m pytest                            # 57 API/service tests (SQLite + mock AI)
TEST_DATABASE_URL=postgresql://... USE_PGVECTOR=true python -m pytest   # same suite on Postgres
python tests/e2e/smoke_test.py --base http://localhost:3000             # live end-to-end checks
```

The test suite covers auth and JWTs, rate limiting, SSE streaming, PDF and TXT ingestion, RAG citations, semantic search, Kanban and reports, quiz grading, the dashboard, the OpenAI, Anthropic, Gemini and Ollama clients (with fake HTTP transports), LLM-generated content with validation and fallbacks, provider error handling, re-indexing, and **cross-user data isolation for every module**. It has been verified on SQLite and on PostgreSQL 16 with pgvector.

CI (GitHub Actions) is defined in [`.github/ci/ci.yml`](.github/ci/ci.yml). See [.github/ci/README.md](.github/ci/README.md) for the one-line command that enables it.

## Project structure

```
├── backend/                FastAPI app
│   ├── app/
│   │   ├── ai/             provider interfaces; mock, OpenAI-compatible, Anthropic, Gemini, Ollama; JSON output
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

## Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `error: externally-managed-environment` from pip | Your OS protects system Python. Use `./scripts/dev.sh` (it installs into `backend/.venv`), or run `python3 -m venv .venv && source .venv/bin/activate` yourself. |
| `No module named venv` / `ensurepip is not available` | Debian/Ubuntu: `sudo apt install python3-venv` |
| `TypeError: unsupported operand type(s) for \|` on startup | Python is older than 3.11. Install 3.11+. |
| `./scripts/dev.sh: Permission denied` or `bash\r: No such file` | Run `chmod +x scripts/*.sh`. On Windows use **WSL** or Git Bash, and make sure Git didn't convert line endings (`git config core.autocrlf input`). |
| `Port 8000/3000 is already in use` | Another server (or an old run) is still up. Stop it, e.g. `lsof -i :8000`, then `kill <pid>`. |
| Web page loads but every action fails / "Failed to fetch" | The backend isn't running or `BACKEND_URL` is wrong. Check `http://localhost:8000/health`. For `next build`/Docker, `BACKEND_URL` is baked in **at build time**: rebuild after changing it. |
| `no such table: users` | Migrations weren't run in the folder the app uses. SQLite's `./nexus.db` is relative to the **current directory**, so run `alembic upgrade head` and `uvicorn` from `backend/`. |
| Uploaded PDF shows **Failed: No extractable text** | It's a scanned/image-only PDF. OCR isn't supported yet, so use a text-based PDF. |
| `413 File too large` | Raise `MAX_UPLOAD_MB` in `.env`. |
| Docker: `required variable SECRET_KEY is missing` | Run `cp .env.example .env` and set `SECRET_KEY`. |
| Docker: `extension "vector" is not available` | Use the `pgvector/pgvector` image, not plain `postgres`. On managed Postgres, enable the `vector` extension (needs admin rights) or set `USE_PGVECTOR=false`. |
| App refuses to start: `SECRET_KEY must be set to a strong random value` | This is intentional when `ENVIRONMENT=production`. Generate one with `python -c "import secrets;print(secrets.token_urlsafe(48))"`. |
| Search/RAG results got worse (or empty) after switching embedding provider | Old vectors came from a different model. Open **Settings → AI & system → Re-index**. |
| Quizzes/flashcards show a "rule-based" badge with a real provider configured | The model's output failed validation twice or the call failed. Check the backend log (`structured generation failed` / `invalid structured output`). Small local models may need a bigger one, e.g. `OLLAMA_MODEL=qwen2.5:7b`. |
| `no such column: quizzes.meta` (or similar) after updating | Run `cd backend && alembic upgrade head`. Databases created by the app's auto `create_all` (no migration history) get new columns automatically on startup. |
| `AI provider error: … 401` | Wrong or missing API key for the selected provider. Settings shows the exact problem. |
| Ollama works locally but not in Docker | Compose uses `OLLAMA_DOCKER_URL` (default `http://host.docker.internal:11434`). Make Ollama listen on all interfaces: `OLLAMA_HOST=0.0.0.0 ollama serve`. |
| `429 Rate limit exceeded` | Too many requests per minute from one IP. Wait, or raise `RATE_LIMIT_PER_MINUTE`. |

## Documentation

- [Architecture](docs/ARCHITECTURE.md): components, request flows, the RAG pipeline, and the AI provider layer
- [API reference](docs/API.md): every endpoint (interactive docs live at `/docs`)
- [Database](docs/DATABASE.md): schema, relationships, migrations, pgvector
- [Security](docs/SECURITY.md): threat model and controls
- [Roadmap](docs/ROADMAP.md): the 10-phase plan and what's next
- [Contributing](CONTRIBUTING.md)

## License

[MIT](LICENSE)
