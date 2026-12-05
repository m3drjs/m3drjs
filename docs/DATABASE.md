# Database

The ORM is SQLAlchemy 2.x and migrations use Alembic (`backend/alembic/`).

| Environment | Database | Vector search |
| --- | --- | --- |
| Local dev / tests | SQLite (`sqlite:///./nexus.db`) | Python cosine similarity |
| Docker / production | PostgreSQL 16 + pgvector | `USE_PGVECTOR=true` → in-database `<=>` |

The test suite passes on both (verified with PostgreSQL 16 and pgvector 0.6). `postgres://` and `postgresql://` URLs are normalized automatically to the psycopg 3 driver.

## Entity relationships

```
users ─┬─< conversations ─< messages
       ├─< documents ─< document_chunks (embedding)
       ├─< categories ─< notes (embedding) >─< tags   (via note_tags)
       ├─< projects ─< tasks
       ├─< tasks (project optional)
       ├─< quizzes        (document optional)
       ├─< flashcards     (document optional)
       └─< study_plans ─< learning_sessions
```

Every user-owned table has an indexed `user_id` foreign key with `ON DELETE CASCADE`. Every query in the services and routers filters by it.

## Tables

| Table | Key columns | Notes |
| --- | --- | --- |
| `users` | `email` (unique), `hashed_password`, `is_active`, `is_superuser`, `preferences` JSON | `preferences`: theme, enable_memory |
| `conversations` | `title`, `model`, `system_prompt`, `is_archived` | `updated_at` is bumped on every reply |
| `messages` | `conversation_id`, `role`, `content`, `tokens`, `meta` JSON | `meta` holds model, provider and citations |
| `documents` | `original_name`, `content_type`, `size`, `status`, `error`, `page_count`, `char_count`, `summary` JSON | `status`: processing, ready or failed |
| `document_chunks` | `document_id`, `user_id`, `index`, `content`, `page_start`, `page_end`, `embedding` JSON | `user_id` is denormalized for fast scoped search |
| `categories` | `name`, `color` | |
| `notes` | `title` (unique per user), `body`, `category_id`, `is_favorite`, `embedding` JSON | |
| `tags` / `note_tags` | `name` / (`note_id`, `tag_id`) | Many-to-many |
| `projects` | `name`, `description`, `color`, `status` | Deleting a project deletes its tasks |
| `tasks` | `title`, `status` (indexed), `priority`, `due_date`, `order`, `project_id` | `status` doubles as the Kanban column |
| `quizzes` | `title`, `document_id`, `questions` JSON, `meta` JSON | `[{question, options[], answer_index, explanation}]`; `meta = {generator: llm\|rules, provider, model}` |
| `flashcards` | `front`, `back`, `ease`, `last_reviewed`, `document_id`, `meta` JSON | `meta` as above |
| `study_plans` | `title`, `goal`, `schedule` JSON, `meta` JSON | `[{day, focus, minutes, tasks[]}]` |
| `learning_sessions` | `study_plan_id`, `duration_minutes`, `score`, `note` | Quiz submissions also create sessions |

## Embeddings and pgvector

Embeddings are stored as JSON arrays of floats (default 384 dimensions, `EMBEDDING_DIM`). This keeps one schema that works on every database.

With `USE_PGVECTOR=true` on PostgreSQL:

- The app runs `CREATE EXTENSION IF NOT EXISTS vector`, both at startup and during migrations.
- Similarity search becomes `ORDER BY CAST(embedding::text AS vector) <=> :query LIMIT k`, so ranking happens inside the database.

For very large corpora, the next step is a native `vector(N)` column with an HNSW index (see the [Roadmap](ROADMAP.md)).

## Migrations

```bash
cd backend
alembic upgrade head                                 # apply
alembic revision --autogenerate -m "add something"  # after changing models
alembic check                                        # verify models match migrations
```

The URL comes from `DATABASE_URL`, not from `alembic.ini`. For quick local runs, the app also calls `create_all` on startup. In production, use migrations: the Docker image runs `alembic upgrade head` before starting.
