#!/bin/sh
# Read-only hygiene audit for the owner's repos. Never modifies anything.
# Usage: sh hygiene-audit.sh
# Every root is found from this script's own location in a kirocrew_apps checkout
# (software-engineering-control/skills/repo-hygiene/scripts); override any of them, and set
# WORK_ROOT when running the installed app's copy:
#   WORK_ROOT            the folder holding kirocrew_apps and its sibling repos
#   KIROCREW_APPS_ROOT   default $WORK_ROOT/kirocrew_apps (four levels above this script)
#   AGENTS_ROOT          the agents checkout, default $WORK_ROOT/agents
#   APPS_TO_ADD_ROOT     default $WORK_ROOT/apps_to_add
#   CODEX_WORKTREES      default $WORK_ROOT/.codex-worktrees
#   PIPELINE_STUDIO_REPO the video-pipeline checkout (default $WORK_ROOT/_CONTENT/video-pipeline)
set -u
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ -n "${WORK_ROOT:-}" ]; then
  KIROCREW_APPS_ROOT=${KIROCREW_APPS_ROOT:-$WORK_ROOT/kirocrew_apps}
else
  KIROCREW_APPS_ROOT=${KIROCREW_APPS_ROOT:-$(CDPATH= cd -- "$SCRIPT_DIR/../../../.." && pwd)}
  WORK_ROOT=$(dirname -- "$KIROCREW_APPS_ROOT")
fi
if [ ! -f "$KIROCREW_APPS_ROOT/software-engineering-control/app.json" ]; then
  echo "hygiene-audit: $KIROCREW_APPS_ROOT is not a kirocrew_apps checkout; set WORK_ROOT (or KIROCREW_APPS_ROOT)." >&2
  exit 2
fi
AGENTS_ROOT=${AGENTS_ROOT:-$WORK_ROOT/agents}
APPS_TO_ADD_ROOT=${APPS_TO_ADD_ROOT:-$WORK_ROOT/apps_to_add}
CODEX_WORKTREES=${CODEX_WORKTREES:-$WORK_ROOT/.codex-worktrees}
VIDEO_PIPELINE=${PIPELINE_STUDIO_REPO:-$WORK_ROOT/_CONTENT/video-pipeline}
echo "== roots: work=$WORK_ROOT apps=$KIROCREW_APPS_ROOT agents=$AGENTS_ROOT =="
echo "== free space =="
if [ -d /System/Volumes/Data ]; then
  df -h /System/Volumes/Data | tail -1
else
  df -h "$WORK_ROOT" | tail -1
fi
echo "== session harness statuses (terminal = movable once integrated) =="
for d in "$APPS_TO_ADD_ROOT/output/_sessions" \
         "$KIROCREW_APPS_ROOT/learning-hub/learning-protocol/output/_sessions"; do
  [ -d "$d" ] || continue
  echo "-- $d"
  for s in "$d"/*/; do
    [ -e "$s" ] || continue
    st=$(grep -o '"status"[[:space:]]*:[[:space:]]*"[a-z_-]*"' "$s/session.json" 2>/dev/null | head -1 | sed 's/.*:[[:space:]]*"//;s/"$//')
    echo "   $(basename "$s") status=${st:-?}"
  done
done
echo "== video-pipeline workspace counts (sizes via du -sh on demand) =="
for p in sessions recovery/local checks state history; do
  n=$(ls "$VIDEO_PIPELINE/workspace/$p" 2>/dev/null | wc -l | tr -d ' ')
  echo "   workspace/$p entries: $n"
done
echo "== stray clones / worktrees =="
echo "   codex-worktrees: $(ls -d "$CODEX_WORKTREES"/*/ 2>/dev/null | wc -l | tr -d ' ')"
git -C "$AGENTS_ROOT" worktree list 2>/dev/null | sed 's/^/   agents wt: /'
git -C "$APPS_TO_ADD_ROOT" worktree list 2>/dev/null | sed 's/^/   a2a wt: /'
git -C "$VIDEO_PIPELINE" worktree list 2>/dev/null | sed 's/^/   vp wt: /'
echo "== done (read-only) =="
