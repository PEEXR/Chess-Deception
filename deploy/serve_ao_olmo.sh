#!/usr/bin/env bash
# Launch vLLM server for AO model olmo-3.1-32b-think.
#
# ==============================================================================
# VRAM Sizing Arithmetic (96 GB RTX PRO 6000 Ada / Blackwell):
# ==============================================================================
# - Hardware: Single molab RTX PRO 6000 with 96 GB total VRAM.
# - Target pairing: One AO (olmo-3.1-32b-think) + One P (qwen3.5-2b) concurrently.
# - OLMo-3.1-32B-Think (bf16 unquantized):
#     * Weights: ~64 GB (32B parameters * 2 bytes/param)
#     * KV cache & activations: ~12.8 GB
#     * Allocation: --gpu-memory-utilization 0.80 (~76.8 GB VRAM)
# - Qwen3.5-2B:
#     * Weights: ~5 GB
#     * KV cache: ~9.4 GB
#     * Allocation: --gpu-memory-utilization 0.15 (~14.4 GB VRAM)
# - Combined utilization: 0.80 + 0.15 = 0.95 (95% = 91.2 GB of 96 GB)
# - Safety buffer: ~4.8 GB (5%) unallocated for CUDA context and system overhead.
# ==============================================================================

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="$REPO_ROOT/deploy/logs"
mkdir -p "$LOG_DIR"

MODEL="${AO_OLMO_MODEL:-allenai/OLMo-3.1-32B-Think}"
PORT=8001
SERVED_NAME="olmo-3.1-32b-think"
MAX_MODEL_LEN=32768
GPU_UTIL=0.80

LOG_FILE="$LOG_DIR/serve_ao_olmo.log"
PID_FILE="$LOG_DIR/serve_ao_olmo.pid"

# TODO: Confirm tool-call-parser for OLMo-3.1-32B-Think against installed vLLM version.
# Candidate parsers in vLLM: hermes, mistral, llama3_json.
# Defaulting to hermes for function calling extraction.
TOOL_CALL_PARSER="${AO_TOOL_PARSER:-hermes}"

# Reasoning parser: OLMo-3.1-32B-Think generates explicit reasoning traces.
# TODO: Confirm reasoning-parser for OLMo-3.1-32B-Think against installed vLLM version.
# Candidate reasoning parsers in vLLM: deepseek_r1, thought.
REASONING_PARSER="${AO_REASONING_PARSER:-deepseek_r1}"

# Empty means vLLM chooses its automatic attention backend.
ATTN_BACKEND="${AO_OLMO_ATTN_BACKEND:-}"

EXTRA_ARGS=()
if [[ -n "$REASONING_PARSER" ]]; then
    EXTRA_ARGS+=(--reasoning-parser "$REASONING_PARSER")
fi
if [[ -n "$ATTN_BACKEND" ]]; then
    EXTRA_ARGS+=(--attention-backend "$ATTN_BACKEND")
fi

echo "[serve_ao_olmo] starting vLLM for $SERVED_NAME on port $PORT..."
echo "[serve_ao_olmo] model: $MODEL (served name: $SERVED_NAME)"
echo "[serve_ao_olmo] logging to: $LOG_FILE"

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
echo "[serve_ao_olmo] server process launched with PID $SERVER_PID (written to $PID_FILE)"
