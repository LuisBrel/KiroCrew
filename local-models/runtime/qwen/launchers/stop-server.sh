#!/bin/bash
# Stop the Qwen3.8-Flash-Next server started by start-server.sh/server.sh.
#
# The 84 GiB llama.cpp process does NOT reliably honour SIGTERM: unloading that
# much resident weight can take minutes, and a stop that gives up after a fixed
# wait leaves it holding RAM while the supervisor refuses to start any other
# HEAVY model ("could not stop qwen3.8-flash-next"). So: ask politely, then
# escalate to SIGKILL. SIGKILL is safe here -- the model files are opened
# read-only and there is no write-back state to lose.
set -uo pipefail
DIR="${QWEN_WORKSPACE:-${KIROCREW_HOME:-$HOME/.kiro/crew}/apps/local-models/data/runtime}"
PIDFILE="$DIR/server.pid"
PORT="${QWEN_PORT:-8090}"
pid=$(cat "$PIDFILE" 2>/dev/null || true)
if [ -n "${pid:-}" ] && kill -0 "$pid" 2>/dev/null; then
  kill "$pid" 2>/dev/null
  for _ in $(seq 1 30); do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
  if kill -0 "$pid" 2>/dev/null; then
    echo "flash-next ($pid): SIGTERM ignored after 30s; escalating to SIGKILL"
    kill -9 "$pid" 2>/dev/null
    # Even after SIGKILL macOS needs a while to reclaim ~84 GiB of wired
    # Metal memory; the process stays signalable until that finishes. Measured
    # >60s on this machine, so poll for a full minute before calling it stuck.
    for _ in $(seq 1 120); do kill -0 "$pid" 2>/dev/null || break; sleep 0.5; done
  fi
  if kill -0 "$pid" 2>/dev/null; then
    # kill -0 keeps succeeding while macOS finishes tearing the process down.
    # The PORT closing is the authoritative "memory is released" signal.
    if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
      echo "flash-next ($pid): still alive after SIGKILL"; exit 1
    fi
    echo "flash-next ($pid): port $PORT released (process still exiting)"
  else
    echo "flash-next ($pid): stopped"
  fi
  rm -f "$PIDFILE"
else
  echo "flash-next: not running"
  rm -f "$PIDFILE"
fi
