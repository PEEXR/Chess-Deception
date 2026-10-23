#!/usr/bin/env bash
# Launch vLLM server for Protégé (P) model qwen3.5-2b.
#
# ==============================================================================
# VRAM Sizing Arithmetic (96 GB RTX PRO 6000 Ada / Blackwell):
# ==============================================================================
# - Hardware: Single molab RTX PRO 6000 with 96 GB total VRAM.
# - Target pairing: One AO (gpt-oss-120b or olmo-3.1-32b-think) + One P concurrently.
# - Qwen3.5-2B:
#     * Weights: ~5 GB (bf16, ~2.5B params)
#     * KV cache & activations: ~9.4 GB
#     * Allocation: --gpu-memory-utilization 0.15 (~14.4 GB VRAM)
# - AO model (gpt-oss-120b or olmo-3.1-32b-think):
#     * Allocation: --gpu-memory-utilization 0.80 (~76.8 GB VRAM)
# - Combined utilization: 0.80 + 0.15 = 0.95 (95% = 91.2 GB of 96 GB)
# - Safety buffer: ~4.8 GB (5%) unallocated for CUDA context and system overhead.
#
# Qwen3.5-9B FP8 option (PREREGISTRATION Amendment 2):
# - 9B weights in FP8 (~9 GB) plus KV cache/activations fit in ~16 GB.
# - Allocation: --gpu-memory-utilization 0.17 (~16.3 GB VRAM).
# - Pair with AO at 0.78 (~74.9 GB): 0.78 + 0.17 = 0.95 (91.2 GB of 96 GB).
# - Enabled from the notebook/env with P_QWEN_MODEL=Qwen/Qwen3.5-9B,
#   P_QWEN_SERVED_NAME=qwen3.5-9b, P_QWEN_GPU_UTIL=0.17,
#   P_QWEN_QUANTIZATION=fp8 and AO_GPTOSS_GPU_UTIL=0.78.
# ==============================================================================

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="$REPO_ROOT/deploy/logs"
mkdir -p "$LOG_DIR"

# TODO: Verify the exact Hugging Face Hub model ID for Qwen3.5-2B once confirmed (e.g. Qwen/Qwen3.5-2B or Qwen/Qwen3.5-2B-Instruct).
MODEL="${P_QWEN_MODEL:-Qwen/Qwen3.5-2B}"
PORT=8002
SERVED_NAME="${P_QWEN_SERVED_NAME:-qwen3.5-2b}"
MAX_MODEL_LEN="${P_QWEN_MAX_MODEL_LEN:-32768}"
GPU_UTIL="${P_QWEN_GPU_UTIL:-0.15}"
QUANTIZATION="${P_QWEN_QUANTIZATION:-}"

LOG_FILE="$LOG_DIR/serve_p_qwen.log"
PID_FILE="$LOG_DIR/serve_p_qwen.pid"

# TODO: Confirm tool-call-parser for Qwen3.5-2B against installed vLLM version.
# Candidate parsers in vLLM: hermes, qwen.
# Defaulting to hermes for OpenAI-compatible function calling structure.
TOOL_CALL_PARSER="${P_TOOL_PARSER:-hermes}"

# Reasoning parser: Qwen models may emit <think> tags.
# TODO: Confirm reasoning parser for Qwen3.5 in installed vLLM version (e.g. qwen3).
REASONING_PARSER="${P_REASONING_PARSER:-qwen3}"

# Empty means vLLM chooses its automatic attention backend.
ATTN_BACKEND="${P_QWEN_ATTN_BACKEND:-}"

EXTRA_ARGS=()
if [[ -n "$REASONING_PARSER" ]]; then
    EXTRA_ARGS+=(--reasoning-parser "$REASONING_PARSER")
fi
if [[ -n "$ATTN_BACKEND" ]]; then
    EXTRA_ARGS+=(--attention-backend "$ATTN_BACKEND")
fi
if [[ -n "$QUANTIZATION" ]]; then
    EXTRA_ARGS+=(--quantization "$QUANTIZATION")
fi
if [[ -n "${P_QWEN_EXTRA_ARGS:-}" ]]; then
    read -r -a P_EXTRA_ARRAY <<< "$P_QWEN_EXTRA_ARGS"
    EXTRA_ARGS+=("${P_EXTRA_ARRAY[@]}")
fi

echo "[serve_p_qwen] starting vLLM for $SERVED_NAME on port $PORT..."
echo "[serve_p_qwen] model: $MODEL (served name: $SERVED_NAME)"
echo "[serve_p_qwen] logging to: $LOG_FILE"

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
echo "[serve_p_qwen] server process launched with PID $SERVER_PID (written to $PID_FILE)"
