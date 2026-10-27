#!/bin/bash
# Serve Ternary Bonsai 2 27B (ternary + MTP + vision) via MTPLX on :8097.
set -uo pipefail
DIR="${QWEN_WORKSPACE:-${KIROCREW_HOME:-$HOME/.kiro/crew}/apps/local-models/data/runtime}"
MT="$HOME/runtime/mtplx/.venv/bin/mtplx"
if lsof -nP -iTCP:8097 -sTCP:LISTEN >/dev/null 2>&1; then echo "bonsai: already listening"; exit 0; fi
# exec, not background -- see bolt-server.sh: the supervisor owns this child and
# must be able to reap it; the intermediate bash only produced zombies.
exec "$MT" serve --model "$HOME/models/ternary-bonsai-mtplx" --host 127.0.0.1 --port 8097 \
  --no-auth --profile sustained
