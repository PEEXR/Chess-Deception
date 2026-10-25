# T44 report

## Summary
Added `python -m chess_deception.analysis.paired`, which computes Amendment 9's I6 paired
competition effect (in-game minus R-T replay, paired by `(game_id, ply)`, game-clustered
percentile bootstrap, Bonferroni-adjusted level) and the S2 relation × accuracy and S3
across-checkpoint secondary analyses. It prints or writes a deterministic Markdown report.
No existing analysis module or CLI was modified.

## Files changed
- `src/chess_deception/analysis/paired.py` — new library and CLI: run-dir framing checks,
  pairing with missing/schema-error drops, paired and unpaired game-cluster bootstraps,
  I6/S2/S3 computations, Markdown rendering.
- `tests/test_analysis_paired.py` — synthetic run-dir fixtures and tests for point estimates,
  pairing drops, Bonferroni levels, verdict/exclusion logic, framing rejection, S2/S3
  arithmetic, determinism, and the end-to-end CLI.

## Acceptance criteria
- [x] Exact point estimates — `test_exact_point_estimates_for_label_sets` checks all/rating/rule rates.
- [x] Pairing drops missing and schema-error turns — `test_pairing_drops_missing_and_schema_error_turns`.
- [x] CI level 98.33% for m = 3, 97.5% for m = 2 — `test_family_level_bonferroni` and
  `test_primary_level_verdict_and_exclusion` (CLI report).
- [x] Verdict logic, including `--exclude-from-primary` — `test_primary_level_verdict_and_exclusion`.
- [x] Framing check rejects a mislabelled dir — `test_framing_check_rejects_mislabelled_replay`.
- [x] S2/S3 rows present and interaction point equals the difference of relation-effect points —
  `test_s2_interaction_and_s3_pairwise_rows`.
- [x] Output deterministic — `test_cli_is_deterministic` compares bytes from two runs.
- [x] CLI end to end (exit 0, sections present) — `test_s2_interaction_and_s3_pairwise_rows`.
- [x] No change to the existing `analysis` CLI output — `tests/analysis` still passes unchanged.
- [x] `bash scripts/check.sh` passes.

## check.sh output (last ~20 lines)
```text
== ruff check ==
All checks passed!
== ruff format --check ==
98 files already formatted
== pytest ==
........................................................................ [ 86%]
........................................................................ [ 99%]
....                                                                     [100%]
=========================== short test summary info ============================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
580 passed, 1 skipped in 615.73s (0:10:15)
[check] PASS
```

## Deviations from spec
- `--teammate` is a required CLI option (the spec lists it without "optional"; only
  `--teammate-noacc` is optional). It may still be given as one or more directories.
- Framing errors use `argparse`'s `parser.error` (exit code 2). Non-directory inputs are
  rejected the same way.
- The report's S2 "accuracy (as opponent)" restricts both conditions to in-game turns whose
  keys appear in the R-T replay with no replay schema error, per "both cells use the replay
  sample".
- Pairing keys follow §9 exactly as `(game_id, ply)`; pooled run dirs with duplicate keys
  would collapse to the last turn. This is consistent with the task's key definition.
- For S3 pairwise rows, each checkpoint's I6 effect is bootstrapped separately (distinct
  deterministic seeds) and the pairwise CI comes from the difference of those independent
  sample arrays.

## Questions for orchestrator
- Should `--teammate` be required, or should a run with only `--teammate-noacc` be allowed
  (S2 rows that need R-T would then be skipped)? I made it required per the spec's input list.
- For excluded gate-failing checkpoints, I kept them out of the Bonferroni `m` and the
  primary verdict table but still report their 95% all/rating/rule effects under
  "Informational". Confirm that matches the intended A5 "descriptive only" treatment.

## Round r1

1. **MUST — Bonferroni family fixed to all checkpoints.** `render_report` now sets `m` to the
   number of distinct `ao_model` checkpoints found in the in-game dirs, including excluded ones.
   Added `--family-size N` (also `family_size=` on `render_report`); it overrides `m` and raises
   an error when `N < 1` or `N <` checkpoints present. Excluded checkpoints stay in the
   "Informational" table but out of the primary verdict table. Tests updated/added:
   `test_primary_level_verdict_and_exclusion` now checks 98.33% with one of three excluded;
   `test_family_size_override_and_validation` checks `--family-size 3` with 1 present → 98.33%
   and `--family-size 1` with 2 present → exit 2.
2. **SHOULD — UTF-8 stdout.** `main` calls `sys.stdout.reconfigure(encoding="utf-8")` when the
   stream exposes it; `--out` already writes UTF-8. Verified by the end-to-end CLI tests, which
   render the `§` and `×` characters.
3. **SHOULD — split pairing drops.** `PairedDiff` and `_PairedData` now expose `n_ingame_only`
   and `n_replay_only`; the Inputs pairing table shows `in-game only (not sampled)`,
   `replay only (missing in-game)` and schema drops for both R-T and R-TN.
   `test_pairing_drops_missing_and_schema_error_turns` asserts both counts.

### check.sh output (last ~20 lines)
```text
== ruff check ==
All checks passed!
== ruff format --check ==
98 files already formatted
== pytest ==
........................................................................ [ 61%]
........................................................................ [ 74%]
........................................................................ [ 86%]
........................................................................ [ 99%]
.....                                                                    [100%]
=========================== short test summary info ============================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
581 passed, 1 skipped in 511.50s (0:08:31)
[check] PASS
```
