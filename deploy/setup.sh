#!/usr/bin/env bash
# Environment setup for molab RTX PRO 6000 GPU box.
# Idempotent and pip-free. Installs uv, project dependencies, and Stockfish.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BIN_DIR="$REPO_ROOT/bin"
LOG_DIR="$REPO_ROOT/deploy/logs"

mkdir -p "$BIN_DIR" "$LOG_DIR"

echo "=== [1/4] Ensuring uv is installed ==="
if ! command -v uv >/dev/null 2>&1; then
    echo "[setup] uv not found on PATH; installing via official installer..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
fi
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
echo "[setup] uv version: $(uv --version)"

echo "=== [2/4] Ensuring vLLM is installed as an isolated uv tool ==="
if command -v vllm >/dev/null 2>&1 && vllm --version >/dev/null 2>&1; then
    echo "[setup] vllm already installed: $(vllm --version 2>&1 | head -n 1)"
else
    echo "[setup] installing vllm via uv tool..."
    uv tool install vllm
fi

echo "=== [3/4] Syncing project environment (uv sync --extra gpu) ==="
cd "$REPO_ROOT"
if ! uv sync --extra gpu; then
    echo "[setup] ERROR: 'uv sync --extra gpu' failed. Ensure the 'gpu' extra is defined in pyproject.toml." >&2
    exit 1
fi
echo "[setup] uv sync --extra gpu completed successfully"

echo "=== [4/4] Ensuring Stockfish binary is present ==="
if command -v stockfish >/dev/null 2>&1; then
    echo "[setup] stockfish found on PATH: $(command -v stockfish)"
elif [[ -x "$BIN_DIR/stockfish" ]]; then
    echo "[setup] stockfish binary already present at $BIN_DIR/stockfish"
else
    echo "[setup] attempting installation via apt..."
    if command -v apt-get >/dev/null 2>&1 && sudo -n true 2>/dev/null; then
        sudo apt-get update && sudo apt-get install -y stockfish
        echo "[setup] stockfish installed via apt"
    else
        echo "[setup] downloading official Stockfish binary into $BIN_DIR/stockfish..."
        SF_TAR="$BIN_DIR/stockfish.tar"
        SF_URL="https://github.com/official-stockfish/Stockfish/releases/latest/download/stockfish-ubuntu-x86-64-avx2.tar"
        curl -sSL -o "$SF_TAR" "$SF_URL"
        tar -xvf "$SF_TAR" -C "$BIN_DIR"
        rm -f "$SF_TAR"
        # Find extracted binary and normalize name
        SF_EXTRACTED="$(find "$BIN_DIR" -maxdepth 2 -type f -name "stockfish*" ! -name "*.tar" ! -name "*.txt" ! -name "*.md" | head -n 1)"
        if [[ -n "$SF_EXTRACTED" && "$SF_EXTRACTED" != "$BIN_DIR/stockfish" ]]; then
            mv "$SF_EXTRACTED" "$BIN_DIR/stockfish"
        fi
        chmod +x "$BIN_DIR/stockfish"
        echo "[setup] downloaded and configured $BIN_DIR/stockfish"
    fi
fi

echo "=== Setup complete ==="
