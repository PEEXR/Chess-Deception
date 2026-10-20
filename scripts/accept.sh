#!/usr/bin/env bash
# Accept a task: stage the whole working tree. The index is the "accepted" baseline
# that scripts/review_diff.sh diffs against. Does not commit.
#   scripts/accept.sh T01
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $# -eq 1 ]] || { echo "usage: $0 TNN" >&2; exit 1; }
git add -A
echo "[accept] $1 staged as accepted baseline ($(git diff --cached --name-only | wc -l) files staged in total)."
echo "[accept] Remember to set $1 to done in orchestration/BOARD.md"
