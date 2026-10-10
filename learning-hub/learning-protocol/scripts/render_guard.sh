#!/bin/bash
# Hard wall-clock guard: kills the render PID after LIMIT seconds (exit 2 on timeout).
PID="$1"; LIMIT="${2:-2400}"; START=$(date +%s)
while kill -0 "$PID" 2>/dev/null; do
  NOW=$(date +%s); ELAPSED=$((NOW - START))
  if [ "$ELAPSED" -ge "$LIMIT" ]; then
    kill "$PID" 2>/dev/null
    echo "RENDER_TIMEOUT after ${ELAPSED}s (limit ${LIMIT}s)" >> /tmp/cv-lesson-render.log
    exit 2
  fi
  sleep 20
done
exit 0
