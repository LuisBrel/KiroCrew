#!/bin/bash
# Start the Qwen3.8-Flash-Next server (server.sh) detached, with a pidfile/log.
# Used by hand and by the Local Models supervisor.
set -uo pipefail
DIR="${QWEN_WORKSPACE:-${KIROCREW_HOME:-$HOME/.kiro/crew}/apps/local-models/data/runtime}"
cd "$DIR"
if curl -s --max-time 3 http://127.0.0.1:8090/health 2>/dev/null | grep -q '"status":"ok"'; then
  echo "flash-next: already running (8090 health ok)"
  exit 0
fi
echo "flash-next: starting (loads ~84 GiB; ~40 s to ready)"
QWEN_LOG="$DIR/server.log" QWEN_PID="$DIR/server.pid" \
  python3 "$DIR/daemonize.py" /bin/bash "$DIR/server.sh"
echo "flash-next: started -> log: server.log"
