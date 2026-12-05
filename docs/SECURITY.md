# Security

## Controls in place

| Area | Implementation |
| --- | --- |
| **Password storage** | PBKDF2-HMAC-SHA256, 100,000 iterations, 16-byte random salt per password, constant-time comparison (`hmac.compare_digest`). Passwords must be 8–128 characters. Hashes are never returned by the API. |
| **Authentication** | Signed JWT (HS256) with `sub`, `iat` and `exp`. Expiry is configurable (`ACCESS_TOKEN_EXPIRE_MINUTES`). Inactive users are rejected. |
| **Authorization / isolation** | Every user-owned row has `user_id`. Every read, write, delete and vector search filters by the authenticated user. Cross-user access returns **404**, so object existence isn't leaked. Tests cover isolation for every module. Ownership is checked on references too: `project_id`, `category_id`, `document_id` and `study_plan_id`. |
| **Secrets** | Read only from the environment or `.env`, never hard-coded. `.env` is git-ignored, and `.env.example` holds placeholders only. The app **refuses to start** in `ENVIRONMENT=production` if `SECRET_KEY` is the default or shorter than 32 characters. |
| **Input validation** | Pydantic schemas with length limits on every request body. Enumerations (task status and priority) are validated server-side. |
| **File uploads** | Extension allow-list (`.pdf .txt .md .csv .json`), size limit (`MAX_UPLOAD_MB`), empty files rejected. Files are parsed in memory and the raw bytes are never written to disk or served back, which removes path-traversal and stored-file XSS risks. Malformed PDFs fail cleanly with `status=failed`. |
| **Rate limiting** | Sliding-window limiter per client IP and path. Auth and chat-stream endpoints use it. Returns `429` with `Retry-After`. |
| **CORS** | Explicit origin allow-list (`CORS_ORIGINS`). By default the frontend uses a same-origin proxy, so the browser doesn't need CORS at all. |
| **HTTP headers** | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin` and `X-Request-ID` on every response. |
| **SQL injection** | All queries go through SQLAlchemy expressions with bound parameters, including pgvector queries. |
| **XSS** | React escapes output by default. Markdown is rendered with `react-markdown`, without raw HTML. Links open with `rel="noopener noreferrer"`. |
| **Error handling** | Unhandled exceptions are logged server-side with the request ID. Clients get a generic `500`, never stack traces. |
| **Containers** | Backend and frontend images run as non-root users. |
| **Dependencies** | Pinned lower bounds, plus `package-lock.json` for the frontend. |

### AI provider keys

- `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` and `GEMINI_API_KEY` are read only from the environment. They are sent only to the configured provider, in headers (`Authorization`, `x-api-key`, `x-goog-api-key`), never in URLs.
- `GET /system/ai` requires authentication and reports provider, model and status only, never keys.
- Provider error messages shown to users (HTTP 502 or SSE `error` events) contain the HTTP status and the provider's error text, never the key. A test verifies this.
- LLM output used for quizzes, flashcards and plans is parsed as JSON and strictly validated (types, lengths, counts, index ranges) before it is stored.

## Known limitations and hardening roadmap

- **Token storage.** The JWT is kept in `localStorage`. That's simple, but readable by injected scripts. Moving to `HttpOnly`, `SameSite` cookies with CSRF protection is planned.
- **Token revocation.** Tokens are stateless. Logout is client-side, so a leaked token stays valid until it expires. Planned: refresh tokens plus a denylist.
- **Rate limiter.** In-memory and per-process. Multi-instance deployments need Redis.
- **Prompt injection.** Retrieved document text is passed to the LLM as context. With a real LLM, a malicious document could try to steer answers. Mitigations: clear system prompts, per-user data scoping (users can only inject into their own context), and output displayed as plain Markdown without tool execution.
- **Roles.** `is_superuser` exists and `require_superuser` is available, but there are no admin endpoints yet.

## Reporting a vulnerability

Please open a private security advisory on GitHub (**Security → Report a vulnerability**) rather than a public issue. Include steps to reproduce. We aim to respond within 72 hours.
