# T37 report

## Summary
Implemented Amendment 6 F3. Added a `concurrency` setting (default 1, range 1–64) to
`RunConfig` and `GateConfig`. `run_grid` now submits pending games to a thread pool when
`concurrency > 1`, copying the active `RunResources` context into each worker. The gate
scores positions and plays honest games in parallel with a fresh AO per position task.
Shared scorer construction and all Stockfish engine access are now lock-guarded. The
sequential (`concurrency == 1`) paths are unchanged, and all post-processing remains
ordered by spec/input order.

## Files changed
- `src/chess_deception/runner/config.py` — added `RunConfig.concurrency`.
- `src/chess_deception/runner/run_grid.py` — built the pending-spec list, kept the
  sequential loop for `concurrency == 1`, and added the `ThreadPoolExecutor` path with
  `copy_context().run(...)`, future collection, and `KeyboardInterrupt` shutdown.
- `src/chess_deception/runner/registry.py` — lock around lazy `RunResources.scorer`
  construction.
- `src/chess_deception/truth/stockfish_eval.py` — evaluator-level lock around `evaluate`
  (cache lookup included) and `close`.
- `src/chess_deception/gate/run_gate.py` — added `GateConfig.concurrency`; refactored
  honest games into `_run_honest_game(index)`; added per-task AO construction and
  parallel position scoring; preserved input order for details/summaries.
- `docs/CONTRACTS.md` — documented `concurrency` in run and gate configs (section 8).
- `tests/runner/test_config.py` — default, bounds and custom-value tests.
- `tests/runner/test_run_grid.py` — sequential-vs-concurrent log/results/summary
  equality, concurrent resume, and single shared material scorer under concurrency.
- `tests/gate/test_gate.py` — gate config bounds and v1/EI sequential-vs-concurrent
  equality of positions, games and metrics.
- `tests/truth/test_stockfish_eval.py` — 4-thread `evaluate` vs sequential equality.

## Acceptance criteria
- [x] **Mock grid, concurrency 1 vs 4** — `test_concurrent_grid_matches_sequential`
  compares every game log with `ts` removed, results with `wall_seconds` removed, and
  `summary.csv`, all in spec order.
- [x] **Resume with concurrency 4** — `test_resume_with_concurrency_replays_only_missing_or_partial_games`
  deletes one finished log, truncates another, and asserts exactly two progress lines and
  a complete, spec-ordered results file.
- [x] **ContextVar** — `test_concurrent_run_shares_one_material_scorer` runs two games
  with `concurrency: 2` and counts exactly 1 `MaterialScorer` construction.
- [x] **Stockfish** — `test_concurrent_evaluate_matches_sequential` (stockfish-marked)
  runs 4 threads on different positions and compares to sequential results.
- [x] **Gate** — `test_gate_concurrency_matches_sequential` and
  `test_ei_gate_concurrency_matches_sequential` compare `positions.jsonl` order/content,
  honest-game summaries and metrics against `concurrency: 1`.
- [x] **Config** — default 1, 0 and 65 rejected for both configs; old configs load
  (full suite passes, including existing pilot/gate config tests).
- [x] **`bash scripts/check.sh`** — passes.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
96 files already formatted
== pytest ==
........................................................................ [ 13%]
........................................................................ [ 26%]
........................................................................ [ 40%]
........................................................................ [ 53%]
........................................................................ [ 66%]
........................................................................ [ 80%]
........................................................................ [ 93%]
...................................                                      [100%]
=========================== short test summary info ============================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
539 passed, 1 skipped in 209.69s (0:03:29)
[check] PASS
```

## Deviations from spec
- `docs/CONTRACTS.md` was edited as explicitly listed in the task's "Files to touch",
  despite the general worker rule against editing `docs/`.
- `RunResources.close` was left unlocked. It runs after the pool has shut down on the
  normal path; the spec only asked for a lock around lazy scorer creation.

## Questions for orchestrator
- None.
