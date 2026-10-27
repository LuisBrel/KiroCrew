#!/bin/bash
# Stop or remove the Local Models launchd service. Runtime logs are preserved.
set -euo pipefail

LABEL="com.luisbrel.kirocrew-local-models"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
UID_VALUE="$(id -u)"
launchctl bootout "gui/$UID_VALUE/$LABEL" 2>/dev/null || true

if [ "${1:-}" = "--stop-only" ]; then
  echo "Local Models supervisor stopped; plist and runtime logs preserved"
  exit 0
fi

KIRO_HOME="${KIROCREW_HOME:-$HOME/.kiro/crew}"
BACKUP="$KIRO_HOME/apps/local-models/data/service-backups"
if [ -f "$PLIST" ]; then
  mkdir -p "$BACKUP"
  mv "$PLIST" "$BACKUP/$LABEL.plist.$(date -u +%Y%m%dT%H%M%SZ)"
fi
echo "Local Models service removed; runtime logs preserved"
