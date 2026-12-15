#!/bin/bash
# Canonical edit -> mirror to the build checkout and the installed app.
# KiroCrew re-extracts the installed app from the checkout on reload, so never
# edit ~/.kiro/crew/apps/local-models directly.
#
# 2026-12-15: also sync runtime/qwen/* + launchers/* and the launchd plist.
# The old version skipped the supervisor itself, so canonical and deployed
# silently diverged and fixes never reached the running process.
# Restart the supervisor afterwards with --restart.
set -uo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
CK="$SRC/../.build/sessions/qwen38-v31-mtp-local-models-20261106/checkout/local-models"
APP="$HOME/.kiro/crew/apps/local-models"
RESTART=0
[ "${1:-}" = "--restart" ] && RESTART=1
n=0
for D in "$CK" "$APP"; do
  [ -d "$D" ] || continue
  mkdir -p "$D/tools" "$D/launchd"
  cp "$SRC/tools/"*.py "$D/tools/" 2>/dev/null && n=$((n+1))
  cp "$SRC/models.yaml" "$D/" 2>/dev/null
  [ -f "$SRC/ui/src/App.tsx" ] && cp "$SRC/ui/src/App.tsx" "$D/ui/src/App.tsx" 2>/dev/null
  [ -f "$SRC/ui/dist/index.mjs" ] && cp "$SRC/ui/dist/index.mjs" "$D/ui/dist/index.mjs" 2>/dev/null
  cp "$SRC/launchd/"*.plist "$D/launchd/" 2>/dev/null
  echo "mirrored -> $D"
done
# Runtime supervisor + launchers -> installed runtime (the running copy).
RT="$APP/data/runtime"
if [ -d "$RT" ]; then
  mkdir -p "$RT/launchers"
  for f in qwen_supervisor.py supervisor_entry.py qwenctl stack-doctor.sh omlx-dflash-patch.py; do
    [ -f "$SRC/runtime/qwen/$f" ] && cp "$SRC/runtime/qwen/$f" "$RT/$f"
  done
  cp "$SRC"/runtime/qwen/launchers/*.sh "$RT/launchers/" 2>/dev/null
  chmod +x "$RT/qwenctl" "$RT/stack-doctor.sh" "$RT/launchers/"*.sh 2>/dev/null
  echo "runtime synced -> $RT"
  n=$((n+1))
fi
[ "$n" -eq 0 ] && { echo "no destination found" >&2; exit 1; }
if [ "$RESTART" = 1 ]; then
  launchctl kickstart -k "gui/$(id -u)/com.luisbrel.kirocrew-local-models" >/dev/null 2>&1 \
    && echo "supervisor restarted" || echo "supervisor restart FAILED (see launchctl)" >&2
fi
echo "done"
