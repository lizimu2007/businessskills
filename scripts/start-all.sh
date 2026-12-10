#!/usr/bin/env bash
# One-command development start (backend :8000 + frontend :5173).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ ! -x "$ROOT/backend/.venv/bin/python" ] || [ ! -d "$ROOT/frontend/node_modules" ]; then
  echo "Dependencies missing. Run ./scripts/setup.sh first." >&2
  exit 1
fi

cleanup() {
  trap - EXIT INT TERM
  kill 0 2>/dev/null || true
}
trap cleanup EXIT INT TERM

"$ROOT/scripts/start-backend.sh" &
BACKEND_PID=$!
"$ROOT/scripts/start-frontend.sh" &
FRONTEND_PID=$!

echo "Backend PID $BACKEND_PID  ·  Frontend PID $FRONTEND_PID"
echo "Backend : http://127.0.0.1:8000/docs"
echo "Frontend: http://127.0.0.1:5173"
wait
