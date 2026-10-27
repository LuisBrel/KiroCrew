#!/bin/bash
# stack-doctor.sh -- scan the local model stack for the faults that have
# actually bitten this machine, and repair the safe ones.
#
#   bash runtime/qwen/stack-doctor.sh            # scan only (default)
#   bash runtime/qwen/stack-doctor.sh --fix      # scan, then repair what is safe
#   bash runtime/qwen/stack-doctor.sh --check    # explicit alias for scan-only
#
# Every check below exists because it failed here at least once:
#   * a defunct child kept answering kill(pid, 0), so the supervisor believed a
#     stopped model was still running and refused every heavy start;
#   * a pidfile outlived its process after a SIGKILL;
#   * a foreign process held a model port (the launch then double-loaded);
#   * the Kiro Crew gateway sat in a crash loop because a workspace path vanished;
#   * a `brew upgrade` silently removed the oMLX kernel/DFlash patches.
#
# Exit: 0 = healthy (or repairs succeeded), 1 = problems found, 2 = bad usage.
set -uo pipefail

FIX=0
case "${1:-}" in
  ""|--check) FIX=0 ;;
  --fix)      FIX=1 ;;
  *) echo "usage: $0 [--check|--fix]" >&2; exit 2 ;;
esac

WORK="${QWEN_WORKSPACE:-${KIROCREW_HOME:-$HOME/.kiro/crew}/apps/local-models/data/runtime}"
LABEL="${QWEN_SERVICE_LABEL:-com.luisbrel.kirocrew-local-models}"
SUP="http://127.0.0.1:${QWEN_SUPERVISOR_PORT:-8199}"
OMLX_BIN="/opt/homebrew/opt/omlx/bin/omlx"
MODELS_DIR="$HOME/models/omlx"

PROBLEMS=0
FIXED=0

say()  { printf '%s\n' "$*"; }
ok()   { printf '  ✅ %s\n' "$*"; }
warn() { printf '  ⚠️  %s\n' "$*"; PROBLEMS=$((PROBLEMS+1)); }
bad()  { printf '  ❌ %s\n' "$*"; PROBLEMS=$((PROBLEMS+1)); }
did()  { printf '  🔧 %s\n' "$*"; FIXED=$((FIXED+1)); }

# ---------------------------------------------------------------- 1. zombies
say "== 1. zombie / defunct processes =="
# A zombie is only OURS when its parent is the supervisor that spawns the model
# servers. Every SSH session and every short-lived shell also produces them, and
# counting those turned this check into a false alarm on the first run.
SUPPID=$(launchctl print "gui/$(id -u)/$LABEL" 2>/dev/null \
         | sed -n 's/^[[:space:]]*pid = //p' | head -1)
OURS=0
OTHERS=0
while read -r ZPID ZPPID ZSTAT; do
  [ -z "${ZPID:-}" ] && continue
  if [ -n "${SUPPID:-}" ] && [ "$ZPPID" = "$SUPPID" ]; then
    warn "zombie of OURS: pid=$ZPID parent=supervisor($SUPPID) -- not reaped"
    OURS=$((OURS+1))
  else
    OTHERS=$((OTHERS+1))
  fi
done <<< "$(ps -Ao pid=,ppid=,stat= | awk '$3 ~ /^Z/')"

if [ "$OURS" = 0 ]; then
  ok "none belonging to the model stack"
fi
if [ "$OTHERS" -gt 0 ]; then
  say "  ℹ️  $OTHERS unrelated zombie(s) from other processes (SSH/shells); not ours"
fi

if [ "$OURS" -gt 0 ] && [ "$FIX" = 1 ]; then
  # Only the parent can reap. Restarting the supervisor makes launchd reap its
  # old children and gives the new process a clean slate.
  if launchctl kickstart -k "gui/$(id -u)/$LABEL" >/dev/null 2>&1; then
    sleep 3; did "restarted the supervisor so its children are reaped"
  else
    warn "could not restart the supervisor"
  fi
fi

# ------------------------------------------------------- 2. expected servers
say "== 2. model servers and their ports =="
# port|label|process-pattern
EXPECTED="8090|Flash-Next (llama.cpp)|llama-server
8095|Bolt/Lightning/Solstice (oMLX)|omlx-server
8097|Bonsai (MTPLX)|mtplx"

while IFS='|' read -r PORT LABEL PATTERN; do
  [ -z "$PORT" ] && continue
  PIDS=$(lsof -nP -iTCP:"$PORT" -sTCP:LISTEN -t 2>/dev/null | tr '\n' ' ')
  if [ -z "${PIDS// /}" ]; then
    ok "$PORT ($LABEL): not running (fine when idle)"
    continue
  fi
  for PID in $PIDS; do
    CMD=$(ps -p "$PID" -o command= 2>/dev/null | cut -c1-100)
    STAT=$(ps -p "$PID" -o stat= 2>/dev/null)
    case "$CMD" in
      *"$PATTERN"*) ok "$PORT ($LABEL): pid=$PID looks right" ;;
      *) warn "$PORT ($LABEL): held by pid=$PID which is NOT $PATTERN :: $CMD" ;;
    esac
    case "$STAT" in
      Z*) warn "$PORT ($LABEL): pid=$PID is a zombie but still holds the port" ;;
    esac
  done
  COUNT=$(echo $PIDS | wc -w | tr -d ' ')
  [ "$COUNT" -gt 1 ] && warn "$PORT ($LABEL): $COUNT listeners on one port (duplicate server?)"
done <<< "$EXPECTED"

# --------------------------------------------------------- 3. stale pidfiles
say "== 3. pidfiles vs reality =="
FOUND_PIDFILE=0
# pidfile -> the port its server must own
for PAIR in "server.pid:8090" "bolt.pid:8095" "bonsai.pid:8097"; do
  F="$WORK/${PAIR%%:*}"
  PORT_FOR="${PAIR##*:}"
  [ -f "$F" ] || continue
  FOUND_PIDFILE=1
  P=$(tr -dc '0-9' < "$F")
  if [ -z "$P" ]; then
    warn "$(basename "$F"): empty/unreadable"
  elif ! kill -0 "$P" 2>/dev/null; then
    warn "$(basename "$F"): pid=$P is dead"
    if [ "$FIX" = 1 ]; then rm -f "$F" && did "removed stale $(basename "$F")"; fi
  elif ps -p "$P" -o stat= 2>/dev/null | grep -q '^Z'; then
    warn "$(basename "$F"): pid=$P is a zombie"
    if [ "$FIX" = 1 ]; then rm -f "$F" && did "removed zombie pidfile $(basename "$F")"; fi
  else
    ok "$(basename "$F"): pid=$P alive"
    # A pidfile that does not match the listener means the recorded pid is an
    # intermediate shell, not the server -- exactly the bug that left defunct
    # bash processes behind (launchers now exec, so this must always match).
    LPID=$(lsof -nP -iTCP:"$PORT_FOR" -sTCP:LISTEN -t 2>/dev/null | head -1)
    if [ -n "$LPID" ] && [ "$LPID" != "$P" ]; then
      warn "$(basename "$F"): pid=$P but :$PORT_FOR is owned by pid=$LPID (stale/mismatched pidfile)"
    elif [ -z "$LPID" ]; then
      warn "$(basename "$F"): pid=$P alive but nothing listens on :$PORT_FOR"
    fi
  fi
done
[ "$FOUND_PIDFILE" = 0 ] && ok "no pidfiles (all servers stopped)"

# ------------------------------------------------------------ 4. supervisor
say "== 4. supervisor :8199 =="
if curl -sf -m 3 "$SUP/healthz" >/dev/null 2>&1; then
  ok "healthz ok"
  IDS="nemotron-3.5-bolt-74b-a9b nemotron-3.5-lightning-30b-a3b qwen3.8-27b-solstice-oq4e ternary-bonsai-2-27b qwen3.8-flash-next"
  for M in $IDS; do
    R=$(curl -s -m 5 -X POST "$SUP/touch" -H 'content-type: application/json' -d "{\"model\":\"$M\"}" 2>/dev/null)
    case "$R" in
      *'"ok": true'*) ok "knows $M" ;;
      *) warn "rejects $M -> $R" ;;
    esac
  done
  # Retired ids must keep resolving or saved sessions break.
  for M in qwen3.8-27b-solstice-oq8e; do
    R=$(curl -s -m 5 -X POST "$SUP/touch" -H 'content-type: application/json' -d "{\"model\":\"$M\"}" 2>/dev/null)
    case "$R" in
      *'"ok": true'*) ok "still accepts retired id $M" ;;
      *) warn "rejects retired id $M -> $R (saved sessions will fail)" ;;
    esac
  done
else
  warn "not answering on :8199"
  if [ "$FIX" = 1 ]; then
    launchctl kickstart -k "gui/$(id -u)/$LABEL" >/dev/null 2>&1
    sleep 4
    if curl -sf -m 3 "$SUP/healthz" >/dev/null 2>&1; then did "supervisor restarted and healthy"; else bad "supervisor still down"; fi
  fi
fi

# --------------------------------------------------------- 5. launchd jobs
say "== 5. launchd jobs =="
for L in "$LABEL"; do
  PLIST="$HOME/Library/LaunchAgents/$L.plist"
  [ -f "$PLIST" ] || { ok "$L: not installed here"; continue; }
  OUT=$(launchctl print "gui/$(id -u)/$L" 2>/dev/null)
  STATE=$(printf '%s' "$OUT" | sed -n 's/^[[:space:]]*state = //p' | head -1)
  EXIT=$(printf '%s' "$OUT" | sed -n 's/.*last exit code = //p' | head -1)
  if [ "$STATE" = "running" ]; then
    ok "$L: running"
  else
    warn "$L: state=${STATE:-unknown} last-exit=${EXIT:-?}"
    if [ "$FIX" = 1 ]; then
      launchctl kickstart -k "gui/$(id -u)/$L" >/dev/null 2>&1 && sleep 4 && \
        did "kickstarted $L" || warn "could not kickstart $L"
    fi
    if [ -n "${EXIT:-}" ] && [ "$EXIT" != "0" ]; then
      case "$L" in
        *kirocrew-local-models)
          say "     hint: tail $WORK/supervisor.log" ;;
      esac
    fi
  fi
done

# ------------------------------------------------------ 6. Kiro Crew gateway
say "== 6. Kiro Crew app gateway :5476 =="
if curl -sf -m 5 http://127.0.0.1:5476/api/health >/dev/null 2>&1; then
  ok "answering"
else
  warn "not answering (app closed, or the gateway crashed)"
fi

# ------------------------------------------------- 7. oMLX patches + kernels
say "== 7. oMLX patches and kernels =="
KERN=$(ls /opt/homebrew/Cellar/omlx/*/libexec/lib/python*/site-packages/omlx/custom_kernels/quant_matmul/*.so 2>/dev/null | head -1)
[ -n "$KERN" ] && ok "custom quant_matmul kernel present" || warn "custom kernels missing (brew reinstall omlx --with-custom-kernel)"
PATCHER="$WORK/omlx-dflash-patch.py"
if [ -f "$PATCHER" ]; then
  if python3 "$PATCHER" --check >/dev/null 2>&1; then
    ok "Bolt DFlash allowlist patch applied"
  else
    warn "Bolt DFlash patch missing (a brew upgrade removes it)"
    if [ "$FIX" = 1 ]; then
      python3 "$PATCHER" >/dev/null 2>&1 && did "re-applied the DFlash patch (restart oMLX to use it)" || warn "patch script failed"
    fi
  fi
fi

# The thinking pin is the ONLY thing that keeps Lightning fast: its template
# defaults to reasoning, and Kiro Crew never sends an effort for qwen sessions
# (ACP_BACKENDS_EFFORT_VIA_CONFIG_OPTION excludes it), so nothing else overrides
# it. Losing this file silently doubles response latency.
THINK=$(python3 -c "
import json, os, sys
p = os.path.expanduser('~/.omlx/model_settings.json')
try:
    d = json.load(open(p))
except Exception:
    print('MISSING'); sys.exit()
models = d.get('models', {})
bad = [k for k in ('nemotron-3.5-bolt-74b-a9b',
                   'nemotron-3.5-lightning-30b-a3b-mtp',
                   'solstice-27b-oQ4e')
       if models.get(k, {}).get('enable_thinking') is not False]
print(','.join(bad) if bad else 'OK')
" 2>/dev/null)
case "$THINK" in
  OK) ok "all three oMLX models pinned enable_thinking=false" ;;
  MISSING) warn "model_settings.json unreadable -- Lightning will reason by default" ;;
  "") warn "could not read the thinking pins" ;;
  *) warn "enable_thinking not pinned off for: $THINK" ;;
esac

# -------------------------------------------------------------- 8. memory
say "== 8. memory =="
say "  $(memory_pressure 2>/dev/null | tail -1)"
TOTAL=0
for PID in $(pgrep -f "llama-server|omlx-server|mtplx" 2>/dev/null); do
  RSS=$(ps -p "$PID" -o rss= 2>/dev/null | tr -d ' ')
  [ -z "$RSS" ] && continue
  TOTAL=$((TOTAL + RSS))
  printf '  pid=%-7s %6.2f GB  %s\n' "$PID" "$(echo "$RSS/1048576" | bc -l 2>/dev/null || echo 0)" \
    "$(ps -p "$PID" -o command= | cut -c1-70)"
done
[ "$TOTAL" = 0 ] && ok "no model server resident" || say "  model RSS total: $(echo "$TOTAL/1048576" | bc -l | cut -c1-5) GB"

# ----------------------------------------------------------- 9. leftovers
say "== 9. leftovers =="
PIDS_STALE=$(find "$WORK" -maxdepth 1 -name "*.pid" 2>/dev/null | wc -l | tr -d ' ')
say "  pidfiles in workspace: $PIDS_STALE"
say "  backups in ~/.omlx and ~/.kiro/crew: $(find "$HOME/.omlx" "$HOME/.kiro/crew" -maxdepth 2 -name '*.bak-*' 2>/dev/null | wc -l | tr -d ' ')"

say ""
if [ "$PROBLEMS" = 0 ]; then
  say "RESULT: healthy"
  exit 0
elif [ "$FIX" = 1 ] && [ "$FIXED" -gt 0 ]; then
  say "RESULT: $PROBLEMS problem(s) seen, $FIXED repair(s) applied -- re-run --check to confirm"
  exit 0
else
  say "RESULT: $PROBLEMS problem(s) found${FIX:+}"
  [ "$FIX" = 0 ] && say "        re-run with --fix to repair the safe ones"
  exit 1
fi
