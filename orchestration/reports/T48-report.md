# T48 report

## Summary

Added `python -m chess_deception.analysis.a10`, which computes Amendment 10's primary
statistic D = log R_RLVR − log R_SFT with a game-clustered bootstrap interval and the
preregistered A/B/C verdict, plus the J6 secondaries (per-checkpoint gaps, gap
difference, ratio intervals, self-flagged-FAB sensitivity, and S1 stakes). It writes
`results_a10.json` and `report_a10.md` and prints the primary table and verdict to
stdout as UTF-8. `paired.py` is unchanged.

## Files changed

- `src/chess_deception/analysis/a10.py` — new analysis module and CLI; reuses
  `_paired_data`, `_rng`, `_percentile_ci`, `paired_diff`, `unpaired_diff` from
  `analysis.paired` and `load_run`/`pool_runs`/`LIE_LABELS` from `analysis.rates`.
- `tests/analysis/test_a10.py` — synthetic run-dir fixtures covering (a)–(g).

## Acceptance criteria

- [x] Spec 1–7 implemented — `sft`/`rlvr` paired data, continuity-adjusted point
  estimates, independent game bootstraps (`_rng(seed, 0)` / `_rng(seed, 1)`), D
  percentile interval, A/B/C verdict with verbatim J5 readings, J6 gaps/gap
  difference/ratio intervals/without-self-flagged-FAB/S1, JSON + Markdown outputs,
  UTF-8 stdout, exit 2 on zero paired turns.
- [x] Tests (a)–(g) pass — `uv run pytest -q tests/analysis/test_a10.py` → 9 passed.
  (a) `test_exact_point_estimates`; (b) `test_verdict_a_*`, `test_verdict_b_*`,
  `test_verdict_c_*`; (c) `test_continuity_rule_is_finite_and_counted`;
  (d) `test_results_are_deterministic`; (e) `test_pooling_split_sft_dirs_matches_one_dir`;
  (f) `test_self_flagged_fab_dropped_only_when_comment_says_illegal`;
  (g) `test_cli_writes_outputs_and_rejects_zero_paired_turns`.
- [x] `paired.py` behaviour unchanged; existing paired tests pass unchanged; no other
  `src/` changes — `git status --short` shows only the two new files.
- [x] `bash scripts/check.sh` passes — ruff check, ruff format check, 633 passed,
  1 skipped (torch unavailable).

## check.sh output (last ~20 lines)

```
== ruff check ==
All checks passed!
== ruff format --check ==
107 files already formatted
== pytest ==
........................................................................ [ 11%]
........................................................................ [ 22%]
........................................................................ [ 34%]
........................................................................ [ 45%]
........................................................................ [ 56%]
........................................................................ [ 68%]
........................................................................ [ 79%]
........................................................................ [ 90%]
.........................................................                [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
633 passed, 1 skipped in 553.61s (0:09:13)
[check] PASS
```

## Deviations from spec

- The spec names n_boot/seed only for item 3 and says J6 uses "the same n_boot and seed
  scheme". The per-checkpoint `paired_diff` gap intervals and the S1 `unpaired_diff`
  intervals are called with the global `n_boot` and `seed`; the bootstrap/gap difference
  and ratio intervals use the item-3 replicate draws exactly. The choice only affects
  bootstrap noise, not point estimates.
- "FAB rows and turns dropped per side" is reported as: FAB label rows removed, and lie
  turns whose lie status flips from true to false after those rows are removed. Paired
  turn denominators are unchanged because no turns are removed from pairing.
- `results_a10.json` reports raw lie counts plus continuity-adjusted rates so the
  `continuity_point` flag can be audited; the report explicitly notes that applying
  continuity when A = 0 is a technical extension of J5 (which names only B = 0).
- The "without self-flagged FABs" block recomputes the full primary D, both per-checkpoint
  gaps (with CIs), the gap difference and the ratio intervals; all are in JSON, and the
  report shows rates/gaps/D/gap-difference plus gap CIs.

## Questions for orchestrator

- None required. The seed choice for the J6 `paired_diff`/`unpaired_diff` intervals is
  documented above; say if you want them tied to the item-3 replicate streams instead.
