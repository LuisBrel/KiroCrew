#!/bin/bash
# Serve Thinklite 27B 4-bit through MLX with its native Thinklite MTP head.
set -euo pipefail

PORT="${QWEN_THINKLITE_PORT:-8098}"
MLX_VLM="${THINKLITE_MLX_VLM:-$HOME/runtime/mlx-thinklite-27b/.venv/bin/mlx_vlm.server}"
MODEL="${THINKLITE_MLX_MODEL:-$HOME/Models/llm/thinklite-27b-mlx-4bit}"
DRAFT="${THINKLITE_MLX_DRAFT:-$HOME/Models/llm/thinklite-27b-mtp-4bit}"
DIR="${QWEN_WORKSPACE:-${KIROCREW_HOME:-$HOME/.kiro/crew}/apps/local-models/data/runtime}"
APC_DIR="${THINKLITE_APC_DIR:-$DIR/apc-cache}"

if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "thinklite: already listening on $PORT"
  exit 0
fi
if [[ ! -x "$MLX_VLM" ]]; then
  echo "thinklite: mlx_vlm.server is missing: $MLX_VLM" >&2
  exit 66
fi
for path in "$MODEL/config.json" "$DRAFT/config.json"; do
  if [[ ! -f "$path" ]]; then
    echo "thinklite: model artifact is missing: $path" >&2
    exit 66
  fi
done
mkdir -p "$APC_DIR"

# mlx_vlm disables automatic prefix caching by default. Claude Code resends a
# large system/tool prefix on every turn; keep a bounded cache so that prefix is
# not prefetched from scratch each time.
export APC_ENABLED=1
export APC_DISK_ENABLED=1
export APC_DISK_PATH="$APC_DIR"
export APC_DISK_MAX_GB="${THINKLITE_APC_DISK_MAX_GB:-4}"
export APC_MEMORY_MAX_GB="${THINKLITE_APC_MEMORY_MAX_GB:-4}"
export APC_DEFAULT_TENANT="thinklite-27b-mlx-mtp"

# exec, not background: the supervisor owns this process and its pid.
exec "$MLX_VLM" \
  --host 127.0.0.1 \
  --port "$PORT" \
  --model "$MODEL" \
  --draft-model "$DRAFT" \
  --draft-kind mtp \
  --draft-block-size 3 \
  --max-kv-size 65536 \
  --prefill-step-size 2048 \
  --max-num-seqs 1 \
  --log-progress-interval 0 \
  --log-level INFO
