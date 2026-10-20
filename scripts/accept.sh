#!/usr/bin/env bash
# Accept a task: stage the whole working tree and make a local checkpoint commit.
# HEAD/index is the "accepted" baseline that scripts/review_diff.sh diffs against.
# Never pushes.
#   scripts/accept.sh T01 ["short summary"]
#   scripts/accept.sh T02 "summary" -- <paths...>   accept only these paths (parallel tasks)
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $# -ge 1 ]] || { echo "usage: $0 TNN [summary] [-- paths...]" >&2; exit 1; }
id="$1"; summary="${2:-accepted}"
shift $(( $# >= 2 ? 2 : 1 ))
if [[ "${1:-}" == "--" ]]; then
  shift
  git add -A -- "$@"
else
  git add -A
fi
git commit -q -m "$id: $summary

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
echo "[accept] $id committed: $(git log --oneline -1)"
echo "[accept] Remember to set $id to done in orchestration/BOARD.md"
