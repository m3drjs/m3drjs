# API reference

- Base URL: `/api/v1`
- Interactive docs: `/docs` (Swagger UI) and `/redoc`
- OpenAPI schema: `/api/v1/openapi.json`

All endpoints except `register`, `login` and `/health` require `Authorization: Bearer <JWT>`. Resources are always scoped to the authenticated user: another user's IDs return **404**, so the API never reveals whether they exist.

Errors use FastAPI's format: `{"detail": "message"}` (validation errors return a list). Common status codes:

| Code | Meaning |
| --- | --- |
| 401 | Missing or invalid token |
| 404 | Not found, or not yours |
| 409 | Conflict (duplicate email or note title, document not ready) |
| 413 / 415 | Upload too large / unsupported type |
| 422 | Validation error |
| 429 | Rate limited (`Retry-After` header) |
| 502 | The configured AI provider failed. `detail` explains why, e.g. a missing key, 401 or quota |

## System

| Method | Path | Description |
| --- | --- | --- |
| GET | `/health` | `{status, version, environment, ai_provider}` (public) |
| GET | `/system/ai` | Active models: `llm{provider, model, generative, ok, error?}`, `embeddings{provider, model, dim, identity, ok, error?, index{vectors, stale, dim}}`. `stale` counts the current user's vectors made by a different embedding model. No secrets are returned. |
| POST | `/system/reindex` | Re-embed all of the current user's document chunks and notes with the active embedding model → `{chunks, notes, embedding}` |

## Auth (`/auth`)

| Method | Path | Body | Description |
| --- | --- | --- | --- |
| POST | `/auth/register` | `{email, password (≥8), full_name?}` | Create account → `User` (201) |
| POST | `/auth/login` | `{email, password}` | → `{access_token, token_type}` |
| GET | `/auth/me` | | Current user |
| PATCH | `/auth/me` | `{full_name?, preferences?}` | Update profile; preferences are merged (`theme`, `enable_memory`) |
| POST | `/auth/logout` | | Stateless acknowledgement (client discards the token) |

`register` and `login` are rate-limited per IP.

## AI Assistant (`/conversations`)

| Method | Path | Description |
| --- | --- | --- |
| GET | `/conversations?page=&page_size=` | List, newest first, with `message_count` |
| POST | `/conversations` | `{title?, model?, system_prompt?}` → conversation |
| GET | `/conversations/{id}` | Conversation plus `messages[]` |
| PATCH | `/conversations/{id}` | `{title?, is_archived?, system_prompt?}` |
| DELETE | `/conversations/{id}` | Delete with its messages |
| POST | `/conversations/{id}/messages` | Non-streaming chat → `{content, message_id, citations}` |
| POST | `/conversations/{id}/messages/stream` | **SSE** streaming chat |

Chat body: `{ "message": "…", "use_memory": true, "use_documents": false }`

The SSE stream sends one JSON object per `data:` line:

```
data: {"type": "token", "content": "Hello "}
data: {"type": "citations", "citations": [{"chunk_id": 3, "document_id": 1, "document": "paper.pdf", "page": 2, "snippet": "…", "score": 0.41}]}
data: {"type": "done", "conversation_id": 7, "message_id": 42}
```

If the AI provider fails mid-stream (bad key, quota, network), the stream ends with `data: {"type": "error", "message": "AI provider error: …"}` instead of `done`.

## Document Intelligence (`/documents`)

| Method | Path | Description |
| --- | --- | --- |
| POST | `/documents` | `multipart/form-data` field `file` (.pdf .txt .md .csv .json, ≤ `MAX_UPLOAD_MB`). Processes synchronously → `Document` with `status` `ready` or `failed` |
| GET | `/documents?page=&page_size=` | List |
| GET | `/documents/{id}` | Document plus `chunks[]` (`index`, `content`, `page_start`, `page_end`) |
| GET | `/documents/{id}/summary` | `{summary, key_points[]}` |
| POST | `/documents/{id}/ask` | `{question, top_k (1-20)}` → `{answer, citations[{chunk_id, page, snippet}], model}` |
| DELETE | `/documents/{id}` | Delete with its chunks |

## Knowledge Vault (`/knowledge`)

| Method | Path | Description |
| --- | --- | --- |
| GET / POST | `/knowledge/categories` | List / create `{name, color}` |
| DELETE | `/knowledge/categories/{id}` | Delete (notes are kept and uncategorized) |
| GET | `/knowledge/tags` | All tag names |
| GET | `/knowledge/notes?favorite=&category_id=&tag=&query=` | Filtered list (`query` matches title or body) |
| POST | `/knowledge/notes` | `{title, body, tags[], category_id?, is_favorite}` (title unique per user) |
| GET / PATCH / DELETE | `/knowledge/notes/{id}` | Read / update (re-embeds on title or body change) / delete |
| GET | `/knowledge/notes/search?q=&k=` | **Semantic search** → `[{id, title, score}]` |
| GET | `/knowledge/notes/{id}/related?k=` | Most similar notes |

## Productivity (`/productivity`)

| Method | Path | Description |
| --- | --- | --- |
| GET / POST | `/productivity/projects` | List (with `task_count`) / create `{name, description, color, status}` |
| GET / PATCH / DELETE | `/productivity/projects/{id}` | Read / update / delete (also deletes its tasks) |
| GET | `/productivity/tasks?project_id=&status_filter=` | List |
| POST | `/productivity/tasks` | `{title, description, project_id?, status, priority, due_date?, order}` |
| PATCH / DELETE | `/productivity/tasks/{id}` | Update (for example `{status: "done"}`) / delete |
| GET | `/productivity/board?project_id=` | Kanban columns `todo`, `in_progress`, `done` |
| GET | `/productivity/report` | Totals, completion rate, by priority, overdue, 7-day created, 4-week completed |

`status` must be one of `todo`, `in_progress`, `done`. `priority` must be one of `low`, `medium`, `high`.

## Learning Studio (`/learning`)

With a generative provider, quizzes, flashcards and plans are written by the configured LLM and validated. Otherwise (mock provider, or invalid output) deterministic rules are used. `meta.generator` is `"llm"` or `"rules"`.

| Method | Path | Description |
| --- | --- | --- |
| GET | `/learning/quizzes` | List |
| POST | `/learning/quizzes` | `{title, document_id? or text?, num_questions}` → generated multiple-choice quiz with `meta{generator, provider, model}` |
| GET / DELETE | `/learning/quizzes/{id}` | Read / delete |
| POST | `/learning/quizzes/{id}/submit` | `{answers: [optionIndex…]}` → `{score, correct, total, results[]}` (also logs a session) |
| GET / POST | `/learning/flashcards` | List (`?document_id=`) / create `{front, back, document_id?}` |
| POST | `/learning/flashcards/generate` | `{document_id? or text?, count}` → cards (each with `meta`) |
| POST | `/learning/flashcards/{id}/review` | `{rating: 0-3}` (again, hard, good, easy) → updated `ease`, `last_reviewed` |
| DELETE | `/learning/flashcards/{id}` | Delete |
| GET / POST | `/learning/study-plans` | List / create `{title, goal, days (1-30), document_id?}` → `schedule[{day, focus, minutes, tasks[]}]`, `meta` |
| DELETE | `/learning/study-plans/{id}` | Delete |
| GET / POST | `/learning/sessions` | List / log `{study_plan_id?, duration_minutes, score (0-1), note}` |
| GET | `/learning/progress` | Aggregate learning statistics |

## Dashboard

| Method | Path | Description |
| --- | --- | --- |
| GET | `/dashboard` | `counts`, `task_completion_rate`, recent documents and conversations, `pending_tasks`, `productivity` report, `learning` progress, `insights[]` |

## Example

```bash
B=http://localhost:8000/api/v1
TOKEN=$(curl -s -X POST $B/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"demo@nexus.ai","password":"demo-password"}' | jq -r .access_token)

curl -s -X POST $B/documents -H "Authorization: Bearer $TOKEN" -F file=@paper.pdf
curl -s -X POST $B/documents/1/ask -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"question":"What is the main finding?"}'
curl -N -X POST $B/conversations/1/messages/stream -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"message":"Summarize my docs","use_documents":true}'
```
