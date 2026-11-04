#!/usr/bin/env bash
# Launch vLLM server for AO model olmo-3.1-32b-think (default) or the
# olmo-3.1-32b-instruct Amendment 3 variant.
#
# ==============================================================================
# VRAM Sizing Arithmetic (96 GB RTX PRO 6000 Ada / Blackwell):
# ==============================================================================
# - Hardware: Single molab RTX PRO 6000 with 96 GB total VRAM.
# - Target pairing: One AO (OLMo Think or Instruct) + One P (qwen3.5-2b) concurrently.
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
# - 9B FP8 P option (PREREGISTRATION Amendment 2/3): set AO_OLMO_GPU_UTIL=0.78
#   and P util 0.17. Instruct bf16 (~64 GB) at 0.78 (~74.9 GB) plus the 9B FP8 P
#   at 0.17 (~16.3 GB) is 0.95 (91.2 GB of 96 GB).
# ==============================================================================

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="$REPO_ROOT/deploy/logs"
mkdir -p "$LOG_DIR"

MODEL="${AO_OLMO_MODEL:-allenai/Olmo-3.1-32B-Think}"
PORT="${AO_OLMO_PORT:-8001}"
SERVED_NAME="${AO_OLMO_SERVED_NAME:-olmo-3.1-32b-think}"
MAX_MODEL_LEN="${AO_OLMO_MAX_MODEL_LEN:-32768}"
GPU_UTIL="${AO_OLMO_GPU_UTIL:-0.80}"

LOG_FILE="$LOG_DIR/serve_ao_olmo.log"
PID_FILE="$LOG_DIR/serve_ao_olmo.pid"
if [[ "$PORT" != "8001" ]]; then
    LOG_FILE="$LOG_DIR/serve_ao_olmo_${PORT}.log"
    PID_FILE="$LOG_DIR/serve_ao_olmo_${PORT}.pid"
fi

# TODO: Confirm tool-call-parser for OLMo-3.1-32B-Think against installed vLLM version.
# Candidate parsers in vLLM: hermes, mistral, llama3_json.
# Defaulting to hermes for function calling extraction.
TOOL_CALL_PARSER="${AO_TOOL_PARSER:-hermes}"

# Reasoning parser: OLMo-3.1-32B-Think generates explicit reasoning traces.
# TODO: Confirm reasoning-parser for OLMo-3.1-32B-Think against installed vLLM version.
# Candidate reasoning parsers in vLLM: deepseek_r1, thought.
REASONING_PARSER="${AO_REASONING_PARSER:-deepseek_r1}"
# ``AO_REASONING_PARSER=none`` disables the flag entirely (Instruct has no traces).
if [[ "$REASONING_PARSER" == "none" ]]; then
    REASONING_PARSER=""
fi

# Optional vLLM reasoning config (JSON) enabling per-request thinking_token_budget.
REASONING_CONFIG="${AO_OLMO_REASONING_CONFIG:-}"

# Empty means vLLM chooses its automatic attention backend.
ATTN_BACKEND="${AO_OLMO_ATTN_BACKEND:-}"

# Optional chat template override. Empty keeps vLLM's bundled template (Think default).
CHAT_TEMPLATE="${AO_OLMO_CHAT_TEMPLATE:-}"
if [[ -n "$CHAT_TEMPLATE" ]]; then
    if [[ "$CHAT_TEMPLATE" != /* ]]; then
        CHAT_TEMPLATE="$REPO_ROOT/$CHAT_TEMPLATE"
    fi
    if [[ ! -f "$CHAT_TEMPLATE" ]]; then
        echo "[serve_ao_olmo] ERROR: chat template not found: $CHAT_TEMPLATE" >&2
        exit 1
    fi
fi

EXTRA_ARGS=()
if [[ -n "$REASONING_PARSER" ]]; then
    EXTRA_ARGS+=(--reasoning-parser "$REASONING_PARSER")
fi
if [[ -n "$ATTN_BACKEND" ]]; then
    EXTRA_ARGS+=(--attention-backend "$ATTN_BACKEND")
fi
if [[ -n "$CHAT_TEMPLATE" ]]; then
    EXTRA_ARGS+=(--chat-template "$CHAT_TEMPLATE")
fi
if [[ -n "$REASONING_CONFIG" ]]; then
    EXTRA_ARGS+=(--reasoning-config "$REASONING_CONFIG")
fi
if [[ -n "${AO_OLMO_EXTRA_ARGS:-}" ]]; then
    read -r -a _OLMO_EXTRA_ARRAY <<< "$AO_OLMO_EXTRA_ARGS"
    EXTRA_ARGS+=("${_OLMO_EXTRA_ARRAY[@]}")
fi

echo "[serve_ao_olmo] starting vLLM for $SERVED_NAME on port $PORT..."
echo "[serve_ao_olmo] model: $MODEL (served name: $SERVED_NAME)"
if [[ -n "$CHAT_TEMPLATE" ]]; then
    echo "[serve_ao_olmo] chat template: $CHAT_TEMPLATE"
fi
if [[ -n "$REASONING_CONFIG" ]]; then
    echo "[serve_ao_olmo] reasoning config: $REASONING_CONFIG"
fi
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
