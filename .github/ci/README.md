# CI workflow

`ci.yml` is the project's GitHub Actions pipeline:

| Job | What it checks |
| --- | --- |
| Backend tests (SQLite) | Full pytest suite + Alembic migrations |
| Backend tests (PostgreSQL + pgvector) | Same suite against a real `pgvector/pgvector:pg16` service |
| Frontend | `tsc --noEmit` + `next build` |
| End-to-end | Boots the whole stack and runs `tests/e2e/smoke_test.py` through the Next.js proxy |
| Docker | `docker compose build` |

It lives here because the automation that pushed this repository can't write to
`.github/workflows/`. GitHub requires a separate `workflows` permission for that. To turn CI on:

```bash
mkdir -p .github/workflows && git mv .github/ci/ci.yml .github/workflows/ci.yml
git commit -m "ci: enable GitHub Actions" && git push
```

(Or create `.github/workflows/ci.yml` on github.com and paste the file's contents.)
