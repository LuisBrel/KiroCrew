#!/bin/bash
# Stop the oMLX server (Bolt/Lightning/Solstice share it) started by
# bolt-server.sh.
#
# The port -- not `kill -0` -- is the authoritative signal. Unloading tens of
# GiB of wired Metal memory leaves the process signalable for a while after it
# has stopped serving, and the old 30s-and-give-up version then exited 1 and
# left the pidfile behind (the doctor flags that as a stale pidfile).
set -uo pipefail
DIR="${QWEN_WORKSPACE:-${KIROCREW_HOME:-$HOME/.kiro/crew}/apps/local-models/data/runtime}"
PIDFILE="$DIR/bolt.pid"
PORT="${QWEN_OMLX_PORT:-8095}"
pid=$(cat "$PIDFILE" 2>/dev/null || true)

port_open() { lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; }

if [ -n "${pid:-}" ] && kill -0 "$pid" 2>/dev/null; then
  kill "$pid" 2>/dev/null
  for _ in $(seq 1 30); do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
  if kill -0 "$pid" 2>/dev/null; then
    echo "bolt: SIGTERM ignored after 30s; escalating to SIGKILL"
    kill -9 "$pid" 2>/dev/null
    for _ in $(seq 1 60); do kill -0 "$pid" 2>/dev/null || break; sleep 0.5; done
  fi
else
  echo "bolt: not running"
fi

if port_open; then
  echo "bolt: still listening on $PORT"; exit 1
fi
rm -f "$PIDFILE"
echo "bolt: stopped"
