# Orchestrator guide (Claude)

The user wants Claude to work **purely as orchestrator**. Implementation is done by the
worker: **DeepSeek v4.1 Flash (free) via opencode** (`opencode/deepseek-v4.1-flash-free`).
Claude plans, writes task specs, reviews, requests fixes, and does final verification.
Claude does not write product code under `src/` or `tests/` itself — if something is
wrong, it goes back to the worker as a review item. Exceptions: orchestration files
(`docs/`, `orchestration/`, `scripts/` infra, this file) and trivial verification runs.

Project scope: `docs/MVP_PLAN.md`. Interfaces: `docs/CONTRACTS.md`. Worker rules: `AGENTS.md`.
Task status: `orchestration/BOARD.md`.

## Loop per task

1. **Spec** — copy `orchestration/tasks/TEMPLATE.md` to `orchestration/tasks/TNN-slug.md`.
   Be concrete: files, function signatures, edge cases, acceptance criteria that are
   testable. The worker is a fast/cheap model: small, well-bounded tasks (≈ 1–4 files)
   work far better than big ones. Set BOARD status → `in-progress`.
2. **Delegate** — `bash scripts/delegate.sh new TNN` (run in background; it can take
   10–40 min). Output: transcript under `orchestration/logs/`, session id in
   `orchestration/sessions/TNN`, worker report in `orchestration/reports/TNN-report.md`.
3. **Review** — `bash scripts/review_diff.sh` (diff vs last accepted state, incl. new
   files) + read the report + `bash scripts/check.sh`. Check against acceptance
   criteria AND contracts. Don't trust the report's checkboxes; verify.
4. **Fix round** — write `orchestration/reviews/TNN-rK.md` from
   `orchestration/reviews/TEMPLATE.md` (numbered items, MUST/SHOULD, file:line, expected
   behaviour). Then `bash scripts/delegate.sh fix TNN rK` (continues the worker's session;
   add `--fresh` if the session is broken or context is bloated). Repeat 3–4.
   After 3 rounds without convergence: split the task or rewrite the spec.
5. **Accept** — `bash scripts/accept.sh TNN "summary"` (stages + local checkpoint commit;
   HEAD = accepted baseline for the next diff; never pushes — user granted this on
   2026-10-21). Update BOARD → `done`.

## Parallel tasks (worktrees)

Tasks with disjoint files can run in parallel: `git worktree add ../Chess-wt-TNN -b wt-tnn`,
copy `bin/stockfish.exe` in, run that worktree's `scripts/delegate.sh`. Review there.
To merge: in the worktree `git add -A && git commit`, then in main
`git merge --no-ff wt-tnn` (or cherry-pick) once main has no uncommitted work in the
same files; then `git worktree remove ../Chess-wt-TNN`.

**Never edit `scripts/delegate.sh` while a delegation is running** — bash reads scripts
incrementally and the running copy breaks (happened on T06; worker output was fine,
only the summary step crashed — rerun `python -I scripts/summarize_log.py <log> <session_file>`).

**Hung worker:** if a delegation's `orchestration/logs/<id>-*.jsonl` is still 0 bytes
after ~5 min, the request is stuck. Stop the background task, kill leftover processes
(`Get-CimInstance Win32_Process | ? CommandLine -match 'opencode' -and CommandLine -match '<id>'`),
and rerun `delegate.sh new <id>`.
After ANY killed/timed-out worker, also kill its orphaned children — `timeout` only kills
opencode, not the `pytest` / headless-notebook processes it spawned, and they keep
eating CPU (on 2026-10-21 four orphans made the suite take >10 min and caused T17 to
time out). Check with: `Get-CimInstance Win32_Process | ? { $_.Name -match 'python|pytest' -and $_.CommandLine -match 'Ideas\\Chess' }`
— don't kill your own in-flight check.

## Fallback worker

If DeepSeek/opencode is rate-limited or unresponsive: `WORKER=agy bash scripts/delegate.sh ...`
(Gemini 3.8 Flash via `agy`, runs `--sandbox`; no session resume — fix rounds are always fresh).
Running agy with `--dangerously-skip-permissions` is blocked by policy; don't.

## Conventions

- Contract changes are orchestrator decisions: edit `docs/CONTRACTS.md` first, then
  reference the change in the next task/review.
- Keep the user posted with short status lines; summarize each accepted task.
- Final testing (end of milestone): Claude runs `scripts/check.sh` and an end-to-end mock
  game run itself and reports results faithfully.
- Stockfish: needs `STOCKFISH_PATH` or `stockfish` on PATH for the stockfish-marked tests.
- Every gate/pilot/diagnostic run gets a row in `docs/RESULTS.md` (post hoc analyses in its
  exploratory section). Copy molab outputs to `runs/outputs/molab_<date>/` as soon as each run
  step finishes — sandboxes die (molab: 12 h max, 90 min idle timeout; kernel-API pings don't
  count as activity, so the user keeps each notebook tab open) and three runs' raw data were
  lost that way. Copy the
  scratchpad driver scripts that launched a run into `orchestration/molab/<session>/`.
