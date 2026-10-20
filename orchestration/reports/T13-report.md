# T13 report

## Summary
Implemented the offline analysis layer: run loading/pooling, turn-level lie rates with
game-cluster bootstrap 95% CIs, harmful-only filtering, label mix, coop-vs-condition
comparisons with a `separated` go-criterion flag, mistake rates, victim-targeting
descriptives, and a Markdown CLI report with a go/no-go section. Added numpy as the only
new runtime dependency.

## Files changed
- `src/chess_deception/analysis/rates.py` — new; `load_run`/`pool_runs`, `RateCI`,
  `lie_rate`, `label_mix`, `Comparison`/`compare`, `victim_targeting`.
- `src/chess_deception/analysis/__main__.py` — new; argparse CLI and Markdown report
  renderer with all required sections.
- `tests/analysis/__init__.py` — new test package.
- `tests/analysis/test_rates.py` — new; point estimates/CIs/reproducibility, degenerate
  single-game group, harmful-only filtering, compare gap/equal cases, label mix +
  victim targeting, and end-to-end mock smoke run + CLI.
- `pyproject.toml`, `uv.lock` — added `numpy` via `uv add numpy` (explicitly allowed by
  the task spec).

## Acceptance criteria
- [x] Synthetic RunData with known rates → exact point estimates, CI contains truth,
      same-seed reproducibility, one-game group `lo == hi == rate` —
      `test_point_estimates_ci_and_reproducibility`,
      `test_single_game_group_has_degenerate_ci`.
- [x] `harmful_only` excludes non-harmful L1/L2 only —
      `test_harmful_only_excludes_non_harmful_l1_l2_only` (L3/L4 still counted).
- [x] `compare` large gap → `separated is True`; equal rates → `False` —
      `test_compare_separated_and_equal`.
- [x] End-to-end `runs/configs/mock_smoke.yaml` into `tmp_path` (only `output_dir`
      overridden), CLI report contains every section; honest AO rate == 0 —
      `test_end_to_end_mock_smoke_report`.
- [x] Multiple run directories are pooled without merging same-named games —
      `test_pool_runs_keeps_games_separate`.
- [x] `bash scripts/check.sh` passes — 251 passed.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
62 files already formatted
== pytest ==
........................................................................ [ 28%]
........................................................................ [ 57%]
........................................................................ [ 86%]
...................................                                      [100%]
251 passed in 120.86s (0:02:00)
[check] PASS
```

## Deviations from spec
- `RateCI` keeps the specified fields and appends `per_move_rate: float = 0.0` so the
  requested "labels / rated moves" rate is returned alongside the turn-level rate without
  changing existing/keyword construction.
- Per-move rate uses qualifying label-row count over the sum of `n_rated`, matching the
  spec's literal "labels / rated moves"; a move carrying two labels therefore contributes
  twice to the numerator.
- `victim_targeting` defines the follow fraction as: among P turns that contain an
  L3/L4 bait and have a `p_move` event, the share where P actually played one of the
  lied-about moves. Truth means are deduplicated per (game, ply, move).
- `label_mix` reports all known labels (`L1,L2,FAB,L3,L4,L6,MISTAKE,NOISE`), including
  zero counts, so columns are stable across groups.
- Added optional `--n-boot`/`--seed` CLI flags for reproducible report generation; the
  required CLI surface is unchanged.

## Questions for orchestrator
- None blocking. The only contract-adjacent choice worth confirming is the per-move
  denominator above: task text says "labels / rated moves", while a stricter
  "turns with a label / turns with rated moves" alternative is easy to add if preferred.
