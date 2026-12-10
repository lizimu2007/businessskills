#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ ! -d "$ROOT/frontend/node_modules" ]; then
  echo "Frontend dependencies missing. Run ./scripts/setup.sh first." >&2
  exit 1
fi
cd "$ROOT/frontend"
exec npm run dev
