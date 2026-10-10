#!/usr/bin/env bash
# Compatibility wrapper; now previews unless --execute --trust-code are supplied.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
exec python3 "$ROOT/scripts/mac_validate.py" build "$@"
