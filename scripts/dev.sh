#!/usr/bin/env bash
# Run backend + frontend locally without Docker (SQLite + mock AI by default).
# Python packages go into backend/.venv, so system Python is never modified
# (avoids "externally-managed-environment" errors on Debian/Ubuntu/Homebrew).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VENV="$ROOT/backend/.venv"

fail() { echo "✗ $*" >&2; exit 1; }

# ---- prerequisite checks -------------------------------------------------
command -v python3 >/dev/null || fail "python3 not found — install Python 3.11+"
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' \
  || fail "Python 3.11+ required (found $(python3 -V 2>&1))"
command -v node >/dev/null || fail "node not found — install Node.js 20+"
node -e 'process.exit(+process.versions.node.split(".")[0] >= 20 ? 0 : 1)' \
  || fail "Node.js 20+ required (found $(node -v))"

for port in 8000 3000; do
  if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
    fail "Port $port is already in use — stop the other process first"
  fi
done

[ -f "$ROOT/.env" ] || { cp "$ROOT/.env.example" "$ROOT/.env"; echo "▶ Created .env from .env.example"; }

# ---- backend -------------------------------------------------------------
if [ ! -x "$VENV/bin/python" ]; then
  echo "▶ Creating virtualenv in backend/.venv"
  python3 -m venv "$VENV" \
    || fail "Could not create a virtualenv. On Debian/Ubuntu run: sudo apt install python3-venv"
fi
echo "▶ Installing backend dependencies"
"$VENV/bin/python" -m pip install -q --upgrade pip
"$VENV/bin/python" -m pip install -q -r "$ROOT/backend/requirements.txt"

echo "▶ Applying database migrations"
(cd "$ROOT/backend" && "$VENV/bin/alembic" upgrade head)

# ---- frontend ------------------------------------------------------------
echo "▶ Installing frontend dependencies"
(cd "$ROOT/frontend" && npm install --no-audit --no-fund --silent)

cleanup() { kill 0 2>/dev/null || true; }
trap cleanup EXIT INT TERM

echo "▶ Starting API on http://localhost:8000 and web on http://localhost:3000"
(cd "$ROOT/backend" && "$VENV/bin/uvicorn" app.main:app --reload --host 0.0.0.0 --port 8000 --no-access-log) &
(cd "$ROOT/frontend" && BACKEND_URL=http://127.0.0.1:8000 npm run dev) &
wait
