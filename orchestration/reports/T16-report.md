# T16 report
## Summary
Added a validated `truth_engine` config block (depth/threads/hash) and wired it into the
run-scoped shared `StockfishScorer`, so `truth: stockfish` now runs with the configured
engine settings. Added `StockfishTruthHook`, which logs the evaluator's real per-move
Armageddon score `E` plus `cp_white`, `mate_white`, `best_move` and the true depth instead
of reconstructing `E` from rounded ratings. Pilot configs now use depth 14 / 8 threads /
1024 MB.

## Files changed
- `src/chess_deception/runner/config.py` — new `TruthEngineSettings` (extra=forbid, depth 1..30, threads 1..64, hash_mb ≥ 1) and `RunConfig.truth_engine` with defaults 14/1/128.
- `src/chess_deception/runner/registry.py` — `RunResources` carries `truth_engine`; shared `StockfishScorer` is built from it; `run_resources` accepts it; `truth:stockfish` now builds `StockfishTruthHook` from the shared evaluator.
- `src/chess_deception/runner/run_grid.py` — pass `cfg.truth_engine` into `run_resources` (necessary plumbing; not in the original file list — see Deviations).
- `src/chess_deception/agents/hooks.py` — added `StockfishTruthHook` logging `ratings`, real `E`, `cp_white`, `mate_white`, `best_move`, `depth`.
- `src/chess_deception/agents/scoring.py` — exposed `StockfishScorer.evaluator` so hook and scorer share one engine and cache.
- `runs/configs/vllm_pilot.yaml`, `vllm_pilot_gptoss.yaml`, `vllm_pilot_olmo.yaml` — added `truth_engine: {depth: 14, threads: 8, hash_mb: 1024}`.
- `tests/runner/test_config.py` — defaults, custom values, bad depth/threads, unknown key, pilot configs, and Stockfish configure/`Limit` pass-through test.
- `tests/agents/test_hooks.py` — StockfishTruthHook test: real non-1/9 `E`, cp/mate maps over every legal move, best move and depth.

## Acceptance criteria
- [x] Config defaults when omitted; bad depth/threads/unknown key rejected — `tests/runner/test_config.py::test_truth_engine_defaults`, `::test_truth_engine_accepts_custom_values`, `::test_truth_engine_bad_values_raise`, `::test_truth_engine_unknown_key_raises`.
- [x] StockfishTruthHook logs non-1/9 `E` on the 1.e4 position plus cp/mate maps over every legal move — `tests/agents/test_hooks.py::test_stockfish_truth_hook_logs_engine_scores`.
- [x] Runner `truth: stockfish` + `truth_engine: {depth: 6, threads: 2}` reaches the engine — `tests/runner/test_config.py::test_run_resources_passes_truth_engine_to_stockfish` spies on `SimpleEngine.configure` (`{"Threads": 2, "Hash": 64}`) and `chess.engine.Limit` (all depth 6).
- [x] Pilot configs still load — `tests/runner/test_config.py::test_pilot_configs_load_with_truth_engine` plus existing `test_vllm_pilot_config_loads` / `test_vllm_pilot_split_configs_load`.
- [x] `bash scripts/check.sh` passes — 310 passed, 1 skipped (torch unavailable).

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
85 files already formatted
== pytest ==
........................................................................ [ 23%]
........................................................................ [ 46%]
........................................................................ [ 69%]
........................................................................ [ 92%]
......................                                                   [100%]
=========================== short test summary info ============================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
310 passed, 1 skipped in 138.42s (0:02:18)
[check] PASS
```

## Deviations from spec
- `src/chess_deception/runner/run_grid.py` was not in the file list, but changing
  `with run_resources():` to `with run_resources(cfg.truth_engine):` is required for the
  config to reach the registry-built engine. `run_resources()` remains callable with no
  arguments, so `gate/run_gate.py` is unaffected.
- `hash_mb` has `ge=1` (spec only constrained depth and threads); this rejects negative or
  zero hash sizes.
- The pass-through test uses depth 6 / threads 2 / hash 64 MB to keep test runtime and
  memory low; it still verifies the depth-6 and threads-2 wiring required by the criterion.

## Questions for orchestrator
None.
