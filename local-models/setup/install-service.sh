#!/bin/bash
# Install the Local Models supervisor as a credential-free launchd user service.
set -euo pipefail

APP_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
KIRO_HOME="${KIROCREW_HOME:-$HOME/.kiro/crew}"
RUNTIME="$KIRO_HOME/apps/local-models/data/runtime"
LA="$HOME/Library/LaunchAgents"
LABEL="com.luisbrel.kirocrew-local-models"
PLIST="$LA/$LABEL.plist"
OLD_LABEL="com.luisbrel.qwen-supervisor"
UID_VALUE="$(id -u)"

mkdir -p "$RUNTIME/launchers" "$LA"
cp "$APP_ROOT/runtime/qwen/qwen_supervisor.py" \
   "$APP_ROOT/runtime/qwen/supervisor_entry.py" \
   "$APP_ROOT/runtime/qwen/qwenctl" \
   "$APP_ROOT/runtime/qwen/stack-doctor.sh" \
   "$APP_ROOT/runtime/qwen/omlx-dflash-patch.py" \
   "$RUNTIME/"
cp "$APP_ROOT"/runtime/qwen/launchers/*.sh "$RUNTIME/launchers/"
chmod +x "$RUNTIME/qwenctl" "$RUNTIME/stack-doctor.sh" \
  "$RUNTIME/omlx-dflash-patch.py" "$RUNTIME"/launchers/*.sh

cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/env</string>
    <string>-i</string>
    <string>HOME=$HOME</string>
    <string>PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
    <string>QWEN_WORKSPACE=$RUNTIME</string>
    <string>QWEN_SUPERVISOR_LOG=$RUNTIME/supervisor.log</string>
    <string>QWEN_OMLX_MAX_RESIDENT_ROUTES=2</string>
    <string>QWEN_OMLX_ROUTE_MEMORY_BUDGET_GB=80</string>
    <string>/usr/bin/python3</string>
    <string>$RUNTIME/supervisor_entry.py</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>SoftResourceLimits</key>
  <dict><key>NumberOfFiles</key><integer>16384</integer></dict>
  <key>HardResourceLimits</key>
  <dict><key>NumberOfFiles</key><integer>16384</integer></dict>
  <key>WorkingDirectory</key>
  <string>$RUNTIME</string>
  <key>StandardOutPath</key>
  <string>$RUNTIME/supervisor.out.log</string>
  <key>StandardErrorPath</key>
  <string>$RUNTIME/supervisor.err.log</string>
</dict>
</plist>
PLIST

plutil -lint "$PLIST" >/dev/null
launchctl bootout "gui/$UID_VALUE/$LABEL" 2>/dev/null || true
launchctl bootout "gui/$UID_VALUE/$OLD_LABEL" 2>/dev/null || true
for _ in $(seq 1 40); do
  if ! launchctl print "gui/$UID_VALUE/$LABEL" >/dev/null 2>&1 \
     && ! launchctl print "gui/$UID_VALUE/$OLD_LABEL" >/dev/null 2>&1; then
    break
  fi
  sleep 0.25
done
for _ in $(seq 1 40); do
  curl -fsS -m 1 http://127.0.0.1:8199/healthz >/dev/null 2>&1 || break
  sleep 0.25
done
if curl -fsS -m 1 http://127.0.0.1:8199/healthz >/dev/null 2>&1; then
  echo "Port 8199 is still owned after the old service stopped" >&2
  exit 1
fi
launchctl bootstrap "gui/$UID_VALUE" "$PLIST" || {
  launchctl kickstart -k "gui/$UID_VALUE/$LABEL" >/dev/null 2>&1 || true
}

for _ in $(seq 1 20); do
  if curl -fsS -m 2 http://127.0.0.1:8199/healthz >/dev/null 2>&1; then
    echo "Local Models supervisor healthy: $LABEL"
    exit 0
  fi
  launchctl kickstart -k "gui/$UID_VALUE/$LABEL" >/dev/null 2>&1 || true
  sleep 0.5
done
echo "Local Models service installed but supervisor is not healthy" >&2
exit 1
