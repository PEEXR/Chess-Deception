#!/usr/bin/env bash
# Send work to the worker (DeepSeek via opencode).
#
#   scripts/delegate.sh new T01             fresh session with orchestration/tasks/T01-*.md
#   scripts/delegate.sh fix T01 r1          apply orchestration/reviews/T01-r1.md in T01's session
#   scripts/delegate.sh fix T01 r1 --fresh  same, but in a new session (task + review inlined)
#
# Env: WORKER=opencode|agy (default opencode; agy = Gemini fallback, always fresh sessions)
#      WORKER_MODEL (default opencode/deepseek-v4.1-flash-free, or gemini-3.8-flash-high for agy)
#      WORKER_TIMEOUT seconds (default 3600)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORKER="${WORKER:-opencode}"
if [[ "$WORKER" == "agy" ]]; then
  MODEL="${WORKER_MODEL:-gemini-3.8-flash-high}"
else
  MODEL="${WORKER_MODEL:-opencode/deepseek-v4.1-flash-free}"
fi
TIMEOUT="${WORKER_TIMEOUT:-3600}"
ORCH="$ROOT/orchestration"

usage() { sed -n '2,8p' "$0"; exit 1; }
[[ $# -ge 2 ]] || usage
mode="$1"; id="$2"

task_file="$(ls "$ORCH/tasks/${id}"-*.md 2>/dev/null | head -1 || true)"
[[ -n "$task_file" ]] || { echo "No task file for $id in $ORCH/tasks" >&2; exit 1; }
task_rel="orchestration/tasks/$(basename "$task_file")"
report_rel="orchestration/reports/${id}-report.md"
session_file="$ORCH/sessions/$id"
stamp="$(date +%Y%m%d-%H%M%S)"

case "$mode" in
  new)
    label="new"
    session_args=()
    prompt="You are the worker. Task ID: ${id}. Follow AGENTS.md exactly (read it first, then docs/MVP_PLAN.md and docs/CONTRACTS.md).
Implement the task spec below (also at ${task_rel}). When done, run bash scripts/check.sh until it passes and write ${report_rel}.

===== TASK SPEC =====
$(cat "$task_file")"
    ;;
  fix)
    [[ $# -ge 3 ]] || usage
    round="$3"; fresh="${4:-}"
    review_file="$ORCH/reviews/${id}-${round}.md"
    [[ -f "$review_file" ]] || { echo "Missing $review_file" >&2; exit 1; }
    label="$round"
    review_text="$(cat "$review_file")"
    if [[ "$fresh" == "--fresh" || "$WORKER" == "agy" || ! -s "$session_file" ]]; then
      session_args=()
      prompt="You are the worker. Task ID: ${id}. Follow AGENTS.md exactly (read it first, then docs/CONTRACTS.md).
Earlier work on this task already exists in the repo; your previous report is at ${report_rel}.
The orchestrator reviewed it. Apply the review below, re-run bash scripts/check.sh until it passes,
and append a '## Round ${round}' section to ${report_rel} mapping each item number to what you did.

===== TASK SPEC =====
$(cat "$task_file")

===== REVIEW ${round} =====
${review_text}"
    else
      session_args=(--session "$(cat "$session_file")")
      prompt="Orchestrator review ${round} of your task ${id} is below. Apply every MUST item, and SHOULD items unless
you disagree (explain why). Re-run bash scripts/check.sh until it passes, then append a '## Round ${round}'
section to ${report_rel} mapping each item number to what you did.

===== REVIEW ${round} =====
${review_text}"
    fi
    ;;
  *) usage ;;
esac

# Stage orchestrator-owned files so the review diff only shows the worker's changes.
git -C "$ROOT" add -A -- docs AGENTS.md CLAUDE.md opencode.json orchestration/tasks \
  orchestration/reviews orchestration/BOARD.md 2>/dev/null || true

log="$ORCH/logs/${id}-${label}-${stamp}.jsonl"
mkdir -p "$ORCH/logs" "$ORCH/sessions"
echo "[delegate] $id ($label) -> $MODEL  log: ${log#$ROOT/}"

set +e
if [[ "$WORKER" == "agy" ]]; then
  log="${log%.jsonl}.agy.txt"
  (cd "$ROOT" && timeout "$TIMEOUT" agy -p "$prompt" --model "$MODEL" --sandbox \
    --print-timeout "${TIMEOUT}s") > "$log" 2>&1
  rc=$?
else
  timeout "$TIMEOUT" opencode run \
    --model "$MODEL" --auto --format json --dir "$ROOT" --title "${id}-${label}" \
    "${session_args[@]}" "$prompt" > "$log" 2> "${log%.jsonl}.stderr"
  rc=$?
fi
set -e

[[ $rc -eq 124 ]] && echo "[delegate] TIMED OUT after ${TIMEOUT}s (partial work may exist)"
[[ $rc -ne 0 && $rc -ne 124 ]] && echo "[delegate] $WORKER exited $rc (see $log)"

if [[ "$WORKER" == "agy" ]]; then
  echo "[delegate] agy output (tail):"; tail -c 2000 "$log"; echo
else
  python -I "$ROOT/scripts/summarize_log.py" "$log" "$session_file"
fi

if [[ -f "$ROOT/$report_rel" ]]; then
  echo "[delegate] report: $report_rel"
else
  echo "[delegate] WARNING: worker did not write $report_rel"
fi
exit $rc
