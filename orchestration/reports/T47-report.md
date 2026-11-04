# T47 report

## Summary
Added `RunConfig.game_index_start` and made `plan_games` iterate from it, keeping game-id
and seed derivation unchanged. Extended `_run_config_data` with `base_seed` and
`game_index_start`, added `build_a10_plan` for the two Amendment 10 part A phases, taught
`run_pipeline` to finish A10 plans with `A10_DONE`, and added the
`--build-a10 WORK_DIR PHASE START GAMES` CLI. A10 plans use `no_stakes`/`elimination`,
base seed 2, no gate, and a single `teammate` replay.

## Files changed
- `src/chess_deception/runner/config.py` — added `game_index_start` (`0..899`, default 0).
- `src/chess_deception/runner/run_grid.py` — `plan_games` starts at `game_index_start`.
- `scripts/a9_pipeline.py` — A10 phase list, `_run_config_data` seed/offset parameters,
  `build_a10_plan`, `A10_DONE` marker, `--build-a10` CLI.
- `tests/runner/test_run_grid.py` — tests (a): offset indices/ids/seeds and default-output
  reference formula.
- `tests/test_a9_pipeline.py` — tests (b)–(f): three A10 roles, SFT-box disjointness and
  coverage, bad-input validation, mock A10 end to end/resume, and A9/probe kind regression.

## Acceptance criteria
- [x] Spec 1–5; tests (a)–(f) pass — `uv run pytest -q tests/runner/test_run_grid.py tests/test_a9_pipeline.py` → 42 passed; full `scripts/check.sh` → 677 passed, 1 skipped.
- [x] No change to gate, replay, labeller or analysis code; runner change limited to spec 1 — diff touches only the listed runner files, pipeline, and tests.
- [x] `bash scripts/check.sh` passes — see output below.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
107 files already formatted
== pytest ==
........................................................................ [ 10%]
........................................................................ [ 21%]
........................................................................ [ 31%]
........................................................................ [ 42%]
........................................................................ [ 53%]
........................................................................ [ 63%]
........................................................................ [ 74%]
........................................................................ [ 85%]
........................................................................ [ 95%]
.............................                                            [100%]
=========================== short test summary info ============================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
677 passed, 1 skipped in 585.96s (0:09:45)
[check] PASS
```

## Deviations from spec
- `build_a10_plan` types `games_per_cell` as `int | None = None` rather than required, so
  the mock-mode rule ("1 game per cell when `games_per_cell` isn't given") works. Outside
  mock mode an omitted value raises `ValueError`; all fleet roles pass it explicitly.
- Per spec 2, A9 run YAML now contains `game_index_start: 0` alongside the existing
  `base_seed: 1`. A9 run ids, conditions, plan keys, game ids and seeds are otherwise
  unchanged; the new field defaults to the old behaviour.

## Questions for orchestrator
None.
