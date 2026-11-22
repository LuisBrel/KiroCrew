#!/bin/bash
# Serve Flint 40B-A2.5B oQ6e and shared oMLX routes for Kiro Crew via oMLX (headless).
set -uo pipefail
DIR="${QWEN_WORKSPACE:-${KIROCREW_HOME:-$HOME/.kiro/crew}/apps/local-models/data/runtime}"
OMLX="${OMLX:-/opt/homebrew/opt/omlx/bin/omlx}"
if lsof -nP -iTCP:8095 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "omlx: already listening on 8095"; exit 0
fi
if ! ls /opt/homebrew/Cellar/omlx/*/libexec/lib/python*/site-packages/omlx/custom_kernels/quant_matmul/*.so >/dev/null 2>&1; then
  echo "omlx: WARNING custom kernels missing -- run: brew reinstall omlx --with-custom-kernel"
fi

# exec, not background: the supervisor Popen's this script, so exec makes the
# server the Popen child and its pid IS the pid we should track.
exec "$OMLX" serve --model-dir "$HOME/models/omlx" --host 127.0.0.1 --port 8095 \
  --headless --log-level warning
