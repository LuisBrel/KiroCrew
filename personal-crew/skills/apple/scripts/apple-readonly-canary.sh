#!/bin/sh
set -eu

# Lives beside the Apple scripts it checks (moved from the agents repository's
# scripts/agents/ on 2026-10-01). The scripts are stdlib-only, so any python3 works.
HERE=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
PYTHON=$(command -v "${PYTHON:-python3}" || true)

if [ -z "$PYTHON" ]; then
  echo '{"ok": false, "error": "python_missing", "hint": "no python3 on PATH; set PYTHON to an interpreter"}'
  exit 1
fi

exec "$PYTHON" "$HERE/apple-readonly-canary.py"
