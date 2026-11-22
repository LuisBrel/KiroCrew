#!/bin/bash
# Serve GLM-OCR 0.9B (mlx-community/GLM-OCR-8bit) through mlx_vlm.server.
# OCR/VLM task server -- distinct port from thinklite (:8098).
# Model prompts: "Text Recognition:" | "Table Recognition:" | "Formula Recognition:"
set -euo pipefail

PORT="${GLMOCR_PORT:-8097}"
MLX_VLM="${GLMOCR_MLX_VLM:-$HOME/runtime/mlx-thinklite-27b/.venv/bin/mlx_vlm.server}"
MODEL="${GLMOCR_MLX_MODEL:-$HOME/models/omlx/glm-ocr-mlx-8bit}"

if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "glm-ocr: already listening on $PORT"
  exit 0
fi
if [[ ! -x "$MLX_VLM" ]]; then
  echo "glm-ocr: mlx_vlm.server is missing: $MLX_VLM" >&2
  exit 66
fi
if [[ ! -f "$MODEL/config.json" || ! -f "$MODEL/model.safetensors" ]]; then
  echo "glm-ocr: model artifact is missing under $MODEL" >&2
  exit 66
fi

# OCR is single-page, single-tenant work: no drafter, no APC needed.
# KV budget covers one high-resolution page (~4k image tokens) plus output.
exec "$MLX_VLM" \
  --host 127.0.0.1 \
  --port "$PORT" \
  --model "$MODEL" \
  --max-tokens 16384 \
  --max-kv-size 131072 \
  --max-num-seqs 1 \
  --prefill-step-size 2048 \
  --log-progress-interval 0 \
  --log-level INFO
