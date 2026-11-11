#!/bin/bash
# Canonical edit -> mirror to the build checkout and the installed app.
# KiroCrew re-extracts the installed app from the checkout on reload, so never
# edit ~/.kiro/crew/apps/local-models directly.
set -uo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
CK="$HOME/Desktop/kirocrew_apps/.build/sessions/qwen38-v31-mtp-local-models-20261106/checkout/local-models"
APP="$HOME/.kiro/crew/apps/local-models"
n=0
for D in "$CK" "$APP"; do
  [ -d "$D" ] || continue
  mkdir -p "$D/tools"
  cp "$SRC/tools/"*.py "$D/tools/" 2>/dev/null && n=$((n+1))
  cp "$SRC/models.yaml" "$D/" 2>/dev/null
  [ -f "$SRC/ui/src/App.tsx" ] && cp "$SRC/ui/src/App.tsx" "$D/ui/src/App.tsx" 2>/dev/null
  [ -f "$SRC/ui/dist/index.mjs" ] && cp "$SRC/ui/dist/index.mjs" "$D/ui/dist/index.mjs" 2>/dev/null
  echo "mirrored -> $D"
done
[ "$n" -eq 0 ] && { echo "no destination found" >&2; exit 1; }
echo "done"
