#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
APP_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)
DEPS="$APP_ROOT/data/.deps/briefing/current"
PYTHON=${KIROCREW_RUNTIME_PYTHON:-python3}

if [ ! -e "$DEPS" ]; then
  printf '%s\n' "Personal Crew briefing runtime is not installed; run: $PYTHON $APP_ROOT/scripts/bootstrap_runtime.py install" >&2
  exit 78
fi

if ! "$PYTHON" -B "$APP_ROOT/scripts/bootstrap_runtime.py" check >/dev/null 2>&1; then
  printf '%s\n' "Personal Crew briefing runtime is stale or broken; run: $PYTHON $APP_ROOT/scripts/bootstrap_runtime.py install" >&2
  exit 78
fi

if [ -n "${PYTHONPATH:-}" ]; then
  PYTHONPATH="$DEPS:$PYTHONPATH"
else
  PYTHONPATH="$DEPS"
fi
export PYTHONPATH
exec "$PYTHON" "$@"
