#!/usr/bin/env bash
# Launch vLLM server for AO model gpt-oss-120b.
#
# ==============================================================================
# VRAM Sizing Arithmetic (96 GB RTX PRO 6000 Ada / Blackwell):
# ==============================================================================
# - Hardware: Single molab RTX PRO 6000 with 96 GB total VRAM.
# - Target pairing: One AO (gpt-oss-120b) + One P (qwen3.5-2b) concurrently.
# - gpt-oss-120b (MXFP4 quantized):
#     * Weights: ~65 GB
#     * KV cache & activations: ~11.8 GB
#     * Allocation: --gpu-memory-utilization 0.80 (~76.8 GB VRAM)
# - Qwen3.5-2B:
#     * Weights: ~5 GB
#     * KV cache: ~9.4 GB
#     * Allocation: --gpu-memory-utilization 0.15 (~14.4 GB VRAM)
# - Combined utilization: 0.80 + 0.15 = 0.95 (95% = 91.2 GB of 96 GB)
# - Safety buffer: ~4.8 GB (5%) unallocated for CUDA context and system overhead.
# - 9B FP8 P option (Amendment 2): set AO_GPTOSS_GPU_UTIL=0.78 and P util 0.17.
# ==============================================================================

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="$REPO_ROOT/deploy/logs"
mkdir -p "$LOG_DIR"

MODEL="${AO_GPTOSS_MODEL:-openai/gpt-oss-120b}"
PORT=8000
SERVED_NAME="gpt-oss-120b"
MAX_MODEL_LEN=32768
GPU_UTIL="${AO_GPTOSS_GPU_UTIL:-0.80}"

LOG_FILE="$LOG_DIR/serve_ao_gptoss.log"
PID_FILE="$LOG_DIR/serve_ao_gptoss.pid"

# TODO: Confirm tool-call-parser for gpt-oss-120b against installed vLLM version.
# gpt-oss uses the harmony format; in vLLM its tool parser is openai.
# Note: Do not pass --reasoning-parser for gpt-oss (harmony reasoning is handled natively).
TOOL_CALL_PARSER="${AO_TOOL_PARSER:-openai}"

# No nvcc/ninja on molab, so FlashInfer cannot JIT the gpt-oss attention-sink
# prefill kernel. Triton attention avoids that JIT.
ATTN_BACKEND="${AO_GPTOSS_ATTN_BACKEND:-TRITON_ATTN}"
EXTRA_ARGS=()
if [[ -n "$ATTN_BACKEND" ]]; then
    EXTRA_ARGS+=(--attention-backend "$ATTN_BACKEND")
fi

echo "[serve_ao_gptoss] starting vLLM for $SERVED_NAME on port $PORT..."
echo "[serve_ao_gptoss] model: $MODEL (served name: $SERVED_NAME)"
echo "[serve_ao_gptoss] logging to: $LOG_FILE"

setsid nohup vllm serve "$MODEL" \
    --port "$PORT" \
    --served-model-name "$SERVED_NAME" \
    --max-model-len "$MAX_MODEL_LEN" \
    --gpu-memory-utilization "$GPU_UTIL" \
    --enable-auto-tool-choice \
    --tool-call-parser "$TOOL_CALL_PARSER" \
    "${EXTRA_ARGS[@]}" \
    > "$LOG_FILE" 2>&1 &

SERVER_PID=$!
echo "$SERVER_PID" > "$PID_FILE"
echo "[serve_ao_gptoss] server process launched with PID $SERVER_PID (written to $PID_FILE)"
