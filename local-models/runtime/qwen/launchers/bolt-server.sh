#!/bin/bash
# Serve Nemotron 3.5 Bolt 74B-A9B for Kiro Crew via oMLX (open source, headless).
# MLX 4-bit + the bundled LiLiCorr DFlash drafter.
# Upstream oMLX's allowlist excludes `nemotron_h_nano_omni`, so the drafter is
# only used when the bundled omlx-dflash-patch.py is applied (the
# maintain script re-applies it after every upgrade). Measured on M4 Max 128 GB
# with thinking OFF, same 400-token prompt: ~85 tok/s drafted, ~59 undrafted.
set -uo pipefail
DIR="${QWEN_WORKSPACE:-${KIROCREW_HOME:-$HOME/.kiro/crew}/apps/local-models/data/runtime}"
OMLX="${OMLX:-/opt/homebrew/opt/omlx/bin/omlx}"
if lsof -nP -iTCP:8095 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "bolt: already listening on 8095"; exit 0
fi
# --- self-healing after `brew upgrade omlx` -------------------------------
# An upgrade replaces omlx's site-packages, which removes BOTH the DFlash
# allowlist patch and (since the bottle ships without them) the custom kernels.
# Re-applying the patch here means the next start after an upgrade just works,
# instead of depending on someone remembering to run omlx-maintain.sh.
PATCHER="$DIR/omlx-dflash-patch.py"
if [ -f "$PATCHER" ] && ! python3 "$PATCHER" --check >/dev/null 2>&1; then
  echo "bolt: DFlash allowlist patch missing (oMLX upgraded?) -- re-applying"
  python3 "$PATCHER" >/dev/null 2>&1 \
    && echo "bolt: patch re-applied; this start will use the drafter" \
    || echo "bolt: WARNING could not re-apply the patch; starting undrafted"
fi
DRAFTER_PATCHER="$DIR/lilicorr-drafter-patch.py"
if [ -f "$DRAFTER_PATCHER" ] && ! python3 "$DRAFTER_PATCHER" --check >/dev/null 2>&1; then
  echo "bolt: LiLiCorr selector compatibility patch missing -- re-applying"
  python3 "$DRAFTER_PATCHER" --apply >/dev/null 2>&1 || {
    echo "bolt: ERROR LiLiCorr patch could not be applied; refusing to start an unstable drafter" >&2
    exit 1
  }
fi
if ! ls /opt/homebrew/Cellar/omlx/*/libexec/lib/python*/site-packages/omlx/custom_kernels/quant_matmul/*.so >/dev/null 2>&1; then
  echo "bolt: WARNING custom kernels missing -- run: brew reinstall omlx --with-custom-kernel"
fi

# exec, not background: the supervisor Popen's this script, so exec makes the
# server the Popen child and its pid IS the pid we should track. Backgrounding
# left a bash that exited immediately and stayed a zombie under the supervisor.
exec "$OMLX" serve --model-dir "$HOME/models/omlx" --host 127.0.0.1 --port 8095 \
  --headless --log-level warning
