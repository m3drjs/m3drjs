# Architecture

## Overview

```
┌──────────────────────────┐   relative /api/v1/*    ┌────────────────────────────┐
│  Browser                 │ ──────────────────────► │  Next.js 15 (frontend)     │
│  React 19 client pages   │ ◄────── SSE stream ──── │  App Router + rewrites     │
└──────────────────────────┘                         └─────────────┬──────────────┘
                                                                   │ proxy (BACKEND_URL)
                                                     ┌─────────────▼──────────────┐
                                                     │  FastAPI (backend)         │
                                                     │  routers → services → ORM  │
                                                     │        │        │          │
                                                     │   AI provider  vector      │
                                                     │   layer        store       │
                                                     └───────┬────────┬───────────┘
                                                             │        │
                                          OpenAI-compatible  │        │ SQLAlchemy
                                          API (optional)  ◄──┘        ▼
                                                     ┌────────────────────────────┐
                                                     │ PostgreSQL + pgvector      │
                                                     │ (SQLite for dev/tests)     │
                                                     └────────────────────────────┘
```

### Design principles

- **Separation of concerns.** Routers handle HTTP (validation, status codes, auth). Services hold the business logic. Models describe persistence. AI providers sit behind interfaces.
- **Runs anywhere, scales up.** SQLite plus the mock AI with zero configuration. PostgreSQL plus pgvector plus a real LLM through environment variables, with no code changes.
- **Same-origin API.** The browser never talks to `localhost:8000`. Next.js rewrites `/api/v1/*` to the backend, so cookies, CORS and preview proxies stay simple.

## Backend layout

| Layer | Path | Responsibility |
| --- | --- | --- |
| Entry | `app/main.py` | App factory, CORS, request-ID / security-header / timing middleware, router registration, `/health` |
| Config | `app/config.py` | `pydantic-settings`, validated environment (refuses weak `SECRET_KEY` in production) |
| Core | `app/core/` | `security.py` (PBKDF2, JWT), `deps.py` (`CurrentUser`, `DbSession`), `ratelimit.py`, `logging.py` (JSON logs) |
| Data | `app/db/` | Declarative models, engine/session, `init_db`, pgvector extension bootstrap |
| API | `app/routers/` | One router per module, all mounted under `/api/v1` |
| Logic | `app/services/` | Chat, document pipeline, knowledge, productivity, learning, dashboard, vector store |
| AI | `app/ai/` | `LLMProvider` / `EmbeddingProvider` ABCs, `mock.py`, `openai_provider.py`, `registry.py` |

## AI provider layer

```python
class LLMProvider(ABC):
    def complete(self, messages: list[Message]) -> str: ...
    def stream(self, messages: list[Message]) -> Iterator[str]: ...

class EmbeddingProvider(ABC):
    def embed(self, texts: list[str]) -> list[list[float]]: ...
```

`registry.get_llm()` and `registry.get_embedder()` choose an implementation from `AI_PROVIDER` / `EMBEDDING_PROVIDER`.

- **Mock (default).** Deterministic and dependency-free, but meaningful:
  - Embeddings use hashed bag-of-words plus 4-character prefix features, L2-normalized, so related texts really are closer.
  - The LLM does extractive RAG: it ranks context sentences by keyword overlap. It also does extractive summarization with key points, and echo-style chat.
  - This is what makes the whole product testable offline.
- **OpenAI-compatible.** Uses `httpx` for chat completions (normal and streaming SSE) and embeddings. It works with OpenAI, Ollama, vLLM, LM Studio, Groq and others through `OPENAI_BASE_URL`. Tests cover it with `httpx.MockTransport`.

Adding a provider (for example Anthropic or Gemini) means implementing the two ABCs and adding a branch to `registry.py`.

## Request flows

### Streaming chat

1. `POST /conversations/{id}/messages/stream` with `{message, use_memory, use_documents}`.
2. The service builds the history: system prompt plus the last 20 turns if memory is on.
3. If `use_documents` is on, it embeds the question, finds the top-k chunks across the user's documents, and injects a `CONTEXT:` system message. Citations are collected along the way.
4. It persists the user message (auto-titling new chats), then streams provider tokens as SSE events: `{"type":"token"}`, `{"type":"citations"}`, `{"type":"done","message_id"}`.
5. It persists the assistant message along with model and citation metadata.

The frontend reads the stream with `fetch` + `ReadableStream`, renders Markdown progressively, and supports stopping through `AbortController`.

### Document ingestion (RAG pipeline)

```
upload ─► validate (type, size, non-empty)
       ─► extract per page (pypdf / utf-8)
       ─► clean: strip bullet glyphs & control chars, drop running headers/footers
                 (lines repeated on ≥60% of pages), re-join soft-wrapped lines
       ─► chunk: sentence/line units packed into ≤1200-char windows with ~200-char
                 overlap, each chunk tagged with page_start/page_end
       ─► embed chunks ─► store DocumentChunk rows
       ─► summarize (summary + key points) ─► status = ready | failed(reason)
```

**Question answering** embeds the question and runs a vector search limited to that document (top-k). The LLM then answers from the `CONTEXT:` block, and the response returns `citations[{chunk_id, page, snippet}]`.

### Vector search

`services/vector_store.search()` is a single interface with two backends:

- **Default.** Cosine similarity in Python over JSON-stored embeddings. It is portable and works on SQLite.
- **`USE_PGVECTOR=true` on PostgreSQL.** Similarity runs in SQL with pgvector's `<=>` operator (`CAST(embedding::text AS vector)`), so only the top-k rows are returned.

Every search is filtered by `user_id`, so data isolation applies inside retrieval too.

## Frontend layout

| Path | Purpose |
| --- | --- |
| `src/app/page.tsx` | Landing page (redirects signed-in users to the dashboard) |
| `src/app/(auth)/` | Login and registration |
| `src/app/(app)/` | Authenticated area wrapped in `AppShell` (sidebar, theme toggle, auth guard) |
| `src/components/ui/` | shadcn-style primitives (Button, Card, Input, Dialog with Radix, Badge, Toast...) |
| `src/components/providers.tsx` | Auth context (JWT in localStorage, `/auth/me` bootstrap), theme context, toasts |
| `src/lib/api.ts` | Typed fetch client, error normalization, 401 handling, SSE reader |
| `src/lib/types.ts` | TypeScript mirrors of the backend schemas |

Design: dark-first navy and charcoal palette with violet-to-sky accents, defined as CSS variables (`globals.css`), so light mode is a single class switch.

## Deployment

- `docker-compose.yml` runs `pgvector/pgvector:pg16`, the backend (runs `alembic upgrade head`, then uvicorn as a non-root user), and the frontend (Next.js standalone output as a non-root user).
- The frontend's proxy target is compiled at build time (`BACKEND_URL` build arg).
- Stateless backend: horizontal scaling needs a shared rate-limit store (Redis). See the [Roadmap](ROADMAP.md).
