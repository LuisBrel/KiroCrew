#!/bin/bash
# Qwen3.8-Flash-Next (qwen4exp MoE) local server on the M4 Max.
# Unsloth runtime llama.cpp build (has qwen4exp + MTP support compiled in).
# 2026-10-01 v3: MTP toggle (QWEN_MTP=0 disables), draft width QWEN_DRAFT_N,
#                vision projector, ctx 262144 (native max), web UI disabled.
#                Verified live in v2/v3: draft acceptance logged, tools+vision OK.
set -euo pipefail

DIR="${QWEN_FLASH_MODEL_DIR:-$HOME/models/qwen3.8-flash-next}"
MODEL="$DIR/UD-Q3_K_XL/Qwen3.8-Flash-Next-UD-Q3_K_XL-00001-of-00003.gguf"
MTP="$DIR/MTP/mtp-Qwen3.8-Flash-Next-shared-Q8_0.gguf"
MMPROJ="$DIR/mmproj-F16.gguf"
SERVER="${QWEN_LLAMA_SERVER:-$HOME/runtime/unsloth/llama.cpp/build/bin/llama-server}"
PORT="${QWEN_PORT:-8090}"
CTX="${QWEN_CTX:-262144}"
DRAFT_N="${QWEN_DRAFT_N:-2}"
MTP_ON="${QWEN_MTP:-1}"

echo "=== Qwen3.8-Flash-Next server starting ==="
echo "model:  $MODEL"
echo "mtp:    $MTP_ON (draft-mtp, n-max $DRAFT_N) | mmproj: $MMPROJ"
echo "server: $SERVER  port=$PORT ctx=$CTX"

ARGS=( -m "$MODEL" -mm "$MMPROJ" --port "$PORT" --host 127.0.0.1 -ngl 99 \
       --ctx-size "$CTX" --parallel 1 -fa 1 --no-webui )
if [ "$MTP_ON" = "1" ]; then
  ARGS+=( -md "$MTP" --spec-type draft-mtp --spec-draft-n-max "$DRAFT_N" )
fi
exec "$SERVER" "${ARGS[@]}"
