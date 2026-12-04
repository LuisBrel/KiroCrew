#!/bin/sh
# Shared entry point for every harness. It selects only an interpreter with the
# local Laya package and verified checkpoint; it never downloads or falls back
# to a remote model.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PYTHON=$(python3 "$HERE/laya_runtime.py" resolve)
if [ "${1:-}" = "health" ]; then
  shift
  exec "$PYTHON" "$HERE/laya_runtime.py" health "$@"
fi
if [ "${1:-}" = "ego-read" ]; then
  shift
  exec "$PYTHON" "$HERE/laya_ego_executor.py" "$@"
fi
if [ "${1:-}" = "ego-handoff" ]; then
  shift
  exec "$PYTHON" "$HERE/laya_ego_executor.py" --handoff "$@"
fi
exec "$PYTHON" "$HERE/laya_driver.py" "$@"
