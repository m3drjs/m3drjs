# Contributing to NEXUS AI

Thanks for your interest! This guide gets you from clone to pull request.

## Setup

```bash
git clone https://github.com/m3drjs/m3drjs.git nexus-ai && cd nexus-ai
cp .env.example .env
./scripts/dev.sh             # API on :8000, web on :3000 (SQLite + mock AI)
python scripts/seed_demo.py  # optional demo data
```

No API keys are needed: the mock provider powers every AI feature.

## Workflow

1. Create a branch: `feat/<short-name>`, `fix/<short-name>` or `docs/<short-name>`.
2. Make focused changes and add or adjust tests.
3. Run `./scripts/test.sh` (backend tests, frontend type-check and build).
4. Use [Conventional Commits](https://www.conventionalcommits.org/): `feat(documents): add DOCX support`.
5. Open a pull request describing **what** changed and **why**, with screenshots for UI changes.

## Conventions

### Backend
- Routers stay thin (HTTP concerns only). Put logic in `app/services/`.
- **Every** query on user data must filter by `user_id`. Add an isolation test for new resources (see the `*_isolation` tests).
- Validate input with Pydantic schemas in `app/schemas/`.
- After changing models, run `alembic revision --autogenerate -m "..."` and commit the migration. `alembic check` must pass.
- New AI capabilities go through `LLMProvider` / `EmbeddingProvider`, and need a mock path so tests stay offline.

### Frontend
- TypeScript strict mode. Keep `src/lib/types.ts` in sync with backend schemas.
- Use the primitives in `src/components/ui/` and the theme tokens in `globals.css`. Don't hard-code colors for surfaces.
- Call the API through `src/lib/api.ts` with **relative** paths only.
- Every button must do something real. No placeholder actions.

## Reporting issues

Please include steps to reproduce, expected and actual behavior, and logs. Backend logs are JSON and include a `rid` request ID that matches the `X-Request-ID` response header.

For security issues, see [docs/SECURITY.md](docs/SECURITY.md).
