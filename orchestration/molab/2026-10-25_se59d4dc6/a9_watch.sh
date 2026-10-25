#!/usr/bin/env bash
# Health-only watcher: exits when a gate/games/replay step completes, the pipeline fails or finishes,
# or the sandbox is gone. Usage: bash a9_watch.sh SANDBOX_HOST_ID   (looks up URL + token in molab_a9.txt)
P="$(cd "$(dirname "$0")" && pwd)"
read u t < <(grep -oE "https://$1\.sb\.molab\.run/ +[A-Za-z0-9_-]{24,}" /c/Users/systems/Documents/Ideas/Chess/molab_a9.txt)
export MARIMO_TOKEN="$t"
key() { echo "$1" | grep -oE "'completed': \[[^]]*\]" | grep -oE "'(gate|games|replay:[a-z_]+)'" | sort | tr '\n' ' '; }
prev=""; first=1
while true; do
  out=$(python -I "$P/a9_health.py" "$u" 2>&1)
  cur=$(key "$out")
  if [ $first = 1 ]; then prev="$cur"; first=0; fi
  if [ "$cur" != "$prev" ] || echo "$out" | grep -qE "410|'done': True|'failed': '"; then
    echo "$(date -u +%H:%M) CHANGE [$1]"; echo "$out"; exit 0
  fi
  sleep 300
done
