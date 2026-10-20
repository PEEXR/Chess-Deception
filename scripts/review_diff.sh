#!/usr/bin/env bash
# Show everything changed since the last accepted (staged) state, including new files.
#   scripts/review_diff.sh            full diff
#   scripts/review_diff.sh --stat     summary only
#   scripts/review_diff.sh -- <path>  limit to a path
set -euo pipefail
cd "$(dirname "$0")/.."

# Mark untracked files intent-to-add so they appear in `git diff`.
git ls-files --others --exclude-standard -z | xargs -0 -r git add --intent-to-add --

echo "== status =="
git status --short
echo
if [[ "${1:-}" == "--stat" ]]; then
  git diff --stat
else
  git diff --stat
  echo
  git --no-pager diff "$@"
fi
