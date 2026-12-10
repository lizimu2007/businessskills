#!/usr/bin/env bash
# Install backend + frontend dependencies. Requires Python 3.11+ and Node 18+.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

PYTHON=""
for candidate in python3.11 python3.12 python3.13 python3 python; do
  if command -v "$candidate" >/dev/null 2>&1; then
    if "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
      PYTHON="$candidate"
      break
    fi
  fi
done
if [ -z "$PYTHON" ]; then
  echo "Python 3.11+ not found. Install it first: https://www.python.org/downloads/" >&2
  exit 1
fi
echo "Using $($PYTHON --version)"

if [ ! -d "$ROOT/backend/.venv" ]; then
  "$PYTHON" -m venv "$ROOT/backend/.venv"
fi
"$ROOT/backend/.venv/bin/python" -m pip install --upgrade pip
"$ROOT/backend/.venv/bin/python" -m pip install -r "$ROOT/backend/requirements.txt"

cd "$ROOT/frontend"
npm install

if [ ! -f "$ROOT/.env" ]; then
  cp "$ROOT/.env.example" "$ROOT/.env"
  echo "Created .env from .env.example (Mock mode, no API key needed)."
fi
echo ""
echo "Setup complete. Start both apps with:  ./scripts/start-all.sh"
