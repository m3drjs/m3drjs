#!/usr/bin/env bash
# Run backend + frontend locally without Docker (SQLite + mock AI by default).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "▶ Installing backend dependencies"
python3 -m pip install -q -r "$ROOT/backend/requirements.txt"

echo "▶ Applying database migrations"
(cd "$ROOT/backend" && alembic upgrade head)

echo "▶ Installing frontend dependencies"
(cd "$ROOT/frontend" && npm install --no-audit --no-fund --silent)

cleanup() { kill 0 2>/dev/null || true; }
trap cleanup EXIT INT TERM

echo "▶ Starting API on :8000 and web on :3000"
(cd "$ROOT/backend" && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --no-access-log) &
(cd "$ROOT/frontend" && BACKEND_URL=http://127.0.0.1:8000 npm run dev) &
wait
