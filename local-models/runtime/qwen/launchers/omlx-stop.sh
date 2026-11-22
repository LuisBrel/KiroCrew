#!/bin/bash
# Stop the shared oMLX server (Flint/Lightning/Solstice/Occamy) started by
# omlx-server.sh.
set -uo pipefail
DIR="${QWEN_WORKSPACE:-${KIROCREW_HOME:-$HOME/.kiro/crew}/apps/local-models/data/runtime}"
PIDFILE="$DIR/omlx.pid"
PORT="${QWEN_OMLX_PORT:-8095}"
pid=$(cat "$PIDFILE" 2>/dev/null || true)

port_open() { lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; }

if [ -n "${pid:-}" ] && kill -0 "$pid" 2>/dev/null; then
  kill "$pid" 2>/dev/null
  for _ in $(seq 1 30); do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
  if kill -0 "$pid" 2>/dev/null; then
    echo "omlx: SIGTERM ignored after 30s; escalating to SIGKILL"
    kill -9 "$pid" 2>/dev/null
    for _ in $(seq 1 60); do kill -0 "$pid" 2>/dev/null || break; sleep 0.5; done
  fi
else
  echo "omlx: not running"
fi

if port_open; then
  echo "omlx: still listening on $PORT"; exit 1
fi
rm -f "$PIDFILE"
echo "omlx: stopped"
