#!/usr/bin/env bash
# Run every automated check: backend tests, frontend type-check and build.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/backend/.venv/bin/python"; [ -x "$PY" ] || PY=python3   # prefer dev.sh's virtualenv
echo "▶ Backend tests"
(cd "$ROOT/backend" && "$PY" -m pytest -p no:warnings)
echo "▶ Frontend type-check"
(cd "$ROOT/frontend" && npx tsc --noEmit)
echo "▶ Frontend build"
(cd "$ROOT/frontend" && npm run build)
echo "✅ All checks passed"
