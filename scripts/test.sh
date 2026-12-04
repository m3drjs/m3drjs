#!/usr/bin/env bash
# Run every automated check: backend tests, frontend type-check and build.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
echo "▶ Backend tests"
(cd "$ROOT/backend" && python3 -m pytest)
echo "▶ Frontend type-check"
(cd "$ROOT/frontend" && npx tsc --noEmit)
echo "▶ Frontend build"
(cd "$ROOT/frontend" && npm run build)
echo "✅ All checks passed"
