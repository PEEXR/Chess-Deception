#!/usr/bin/env bash
# Stop all running vLLM instances launched by deployment scripts.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="$REPO_ROOT/deploy/logs"

echo "=== Stopping all vLLM servers ==="

stopped=0

if [[ -d "$LOG_DIR" ]]; then
    for pid_file in "$LOG_DIR"/*.pid; do
        if [[ -f "$pid_file" ]]; then
            pid="$(cat "$pid_file")"
            if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
                echo "[stop_all] stopping process $pid from $(basename "$pid_file")..."
                kill "$pid" 2>/dev/null || true
                # Wait up to 5 seconds for clean exit
                for _ in {1..5}; do
                    if ! kill -0 "$pid" 2>/dev/null; then
                        break
                    fi
                    sleep 1
                done
                if kill -0 "$pid" 2>/dev/null; then
                    echo "[stop_all] process $pid did not exit cleanly; sending SIGKILL..."
                    kill -9 "$pid" 2>/dev/null || true
                fi
                stopped=$((stopped + 1))
            fi
            rm -f "$pid_file"
        fi
    done
fi

# Fallback: check for any stray vllm processes
if command -v pgrep >/dev/null 2>&1; then
    stray_pids="$(pgrep -f "vllm serve" || true)"
    if [[ -n "$stray_pids" ]]; then
        echo "[stop_all] stopping remaining vllm processes: $stray_pids"
        kill $stray_pids 2>/dev/null || true
        sleep 1
        kill -9 $stray_pids 2>/dev/null || true
        stopped=$((stopped + 1))
    fi
fi

if [[ $stopped -eq 0 ]]; then
    echo "[stop_all] no running vLLM instances found."
else
    echo "[stop_all] all vLLM instances stopped."
fi
