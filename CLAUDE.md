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
5. **Accept** — `bash scripts/accept.sh TNN` (stages everything with `git add -A`; staged
   index = accepted baseline for the next diff). Update BOARD → `done`.
   No commits unless the user asks.

## Conventions

- Contract changes are orchestrator decisions: edit `docs/CONTRACTS.md` first, then
  reference the change in the next task/review.
- Keep the user posted with short status lines; summarize each accepted task.
- Final testing (end of milestone): Claude runs `scripts/check.sh` and an end-to-end mock
  game run itself and reports results faithfully.
- Stockfish: needs `STOCKFISH_PATH` or `stockfish` on PATH for the stockfish-marked tests.
