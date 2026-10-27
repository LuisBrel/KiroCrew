#!/bin/bash
# Stop the MTPLX Bonsai server started by bonsai-server.sh.
# Same rule as bolt-stop.sh: the PORT decides, and the pidfile always gets
# cleaned when the port is free.
set -uo pipefail
DIR="${QWEN_WORKSPACE:-${KIROCREW_HOME:-$HOME/.kiro/crew}/apps/local-models/data/runtime}"
PIDFILE="$DIR/bonsai.pid"
PORT="${QWEN_BONSAI_PORT:-8097}"
pid=$(cat "$PIDFILE" 2>/dev/null || true)

port_open() { lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; }

if [ -n "${pid:-}" ] && kill -0 "$pid" 2>/dev/null; then
  kill "$pid" 2>/dev/null
  for _ in $(seq 1 30); do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
  if kill -0 "$pid" 2>/dev/null; then
    echo "bonsai: SIGTERM ignored after 30s; escalating to SIGKILL"
    kill -9 "$pid" 2>/dev/null
    for _ in $(seq 1 40); do kill -0 "$pid" 2>/dev/null || break; sleep 0.5; done
  fi
else
  echo "bonsai: not running"
fi

if port_open; then
  echo "bonsai: still listening on $PORT"; exit 1
fi
rm -f "$PIDFILE"
echo "bonsai: stopped"
