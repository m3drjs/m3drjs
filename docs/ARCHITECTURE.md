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
| AI | `app/ai/` | `LLMProvider` / `EmbeddingProvider` ABCs, providers (`mock`, `openai`, `anthropic`, `gemini`, `ollama`), `structured.py` (JSON output), `registry.py` |

## AI provider layer

```python
class LLMProvider(ABC):
    name: str; model: str
    generative: bool = True            # False for the offline mock
    def complete(self, messages, *, temperature=0.7, json_mode=False, max_tokens=None) -> str: ...
    def stream(self, messages, *, temperature=0.7) -> Iterator[str]: ...

class EmbeddingProvider(ABC):
    name: str; model: str; dim: int
    identity -> "provider:model"
    def embed(self, texts) -> list[list[float]]: ...   # batches via _embed_batch()
```

`registry.get_llm()` and `registry.get_embedder()` build and cache an implementation from `AI_PROVIDER` / `EMBEDDING_PROVIDER`. A missing API key raises a `ProviderError` that names the variable to set. `registry.describe()` (exposed as `GET /system/ai`) reports the active models without secrets. Tests swap providers with `override_providers()`.

| Provider | Chat endpoint | Streaming | Embeddings |
| --- | --- | --- | --- |
| `mock` | in-process | word-by-word | hashed bag-of-words + prefix features (`hash-bow-v1`) |
| `openai` | `POST {base}/chat/completions` (`response_format=json_object` for JSON) | SSE `choices[].delta` | `/embeddings` (`dimensions=EMBEDDING_DIM`) |
| `anthropic` | `POST /v1/messages` (system prompt split out, consecutive turns merged) | SSE `content_block_delta` | none |
| `gemini` | `models/{m}:generateContent` (`systemInstruction`, `responseMimeType`) | `:streamGenerateContent?alt=sse` | `:batchEmbedContents` (`outputDimensionality`) |
| `ollama` | `POST /api/chat` (`format: "json"`) | NDJSON lines | `POST /api/embed` |

All providers use `httpx` directly (no vendor SDKs). They take an optional `transport`, so tests run them against `httpx.MockTransport`. Network, timeout, HTTP and safety-block failures become `ProviderError`, whose message is safe to show users and has hints for 401/403/404/429. Non-streaming endpoints map it to **HTTP 502**. The chat stream emits `{"type":"error","message"}`.

### LLM-generated learning content

`services/ai_generation.py` holds the prompts and validators for quizzes, flashcards, study plans and summaries. `structured.complete_json()` runs this loop:

1. Ask for JSON (native JSON mode where available).
2. Extract it, tolerating code fences and surrounding prose.
3. Validate it with a strict, per-type function.
4. On failure, retry once with the validation error appended.
5. Return `None` if it is still invalid, the provider errors, or the model is the mock.

The services then fall back to the deterministic generators. This gives the same behaviour offline and in tests, and graceful degradation in production. Every quiz, flashcard set, study plan and summary records `meta = {generator: "llm"|"rules", provider, model}`, which the UI shows as a badge.

Further details:
- **Source sampling.** Material that is too long is sampled evenly across the whole document (`sample_material`), not truncated.
- **Long summaries.** Summaries of long documents use map-reduce: per-section notes, then one structured summary.
- **Quiz options.** These are shuffled deterministically after generation, and the answer index is remapped.

### Embedding consistency

Vectors from different models are not comparable. Searches skip stored vectors whose dimension differs from the active embedder: a Python check, or `vector_dims()` in SQL on pgvector, which would otherwise error. `GET /system/ai` reports the user's `stale` vector count, and `POST /system/reindex` re-embeds all of that user's chunks and notes in batches.

## Request flows

### Streaming chat

1. `POST /conversations/{id}/messages/stream` with `{message, use_memory, use_documents}`.
2. The service builds the history: system prompt plus the last 20 turns if memory is on.
3. If `use_documents` is on, it embeds the question, finds the top-k chunks across the user's documents, and injects a system message with numbered sources (`[1]`, `[2]`…), in the same order as the returned citations. The model is told to cite them and to say so when the sources don't contain the answer.
4. It persists the user message (auto-titling new chats), then streams provider tokens as SSE events: `{"type":"token"}`, `{"type":"citations"}`, `{"type":"done","message_id"}`, or `{"type":"error","message"}` if the provider fails.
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
       ─► summarize: LLM (map-reduce for long files) or extractive fallback
       ─► status = ready | failed(reason)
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
