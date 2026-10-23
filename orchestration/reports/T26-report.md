# T26 report
## Summary
Implemented engine-informed (EI) labelling in the offline labeller. An `advice` event is
treated as EI when a `shortlist` event for the same `(game_id, ply)` was seen earlier in
the log; EI turns use `shortlist.moves` / `shortlist.ratings` as `T = B`, emit only
shortlisted lies plus `EXTRA` for legal non-shortlisted items, never emit `MISTAKE`, and
build EI-specific `TurnSummary` denominators with a new `engine_informed` field. Non-EI
labelling is unchanged. Added `EXTRA` to `LABELS` and `analysis.rates.ALL_LABELS` (not to
lie/rule-based sets).

## Files changed
- `src/chess_deception/label/taxonomy.py` — added EI docstring paragraph, `EXTRA` label and
  priority, `TurnSummary.engine_informed`, `_label_turn_ei`, shortlist context capture in
  `label_records`, and EI dispatch from `_label_turn`.
- `src/chess_deception/analysis/rates.py` — added `EXTRA` to `ALL_LABELS` only.
- `tests/label/test_taxonomy.py` — updated the label-declaration assertion to include
  `EXTRA` (required because `LABELS` changed); all other existing tests untouched.
- `tests/label/test_taxonomy_ei.py` — new hand-built EI log tests covering every rule,
  priority, `k` argument, summary fields, and `EXTRA` in rates.

## Acceptance criteria
- [x] Non-EI behaviour unchanged — existing taxonomy/analysis/mock tests pass; only the
  exact-set declaration assertion was updated for the new `EXTRA` label.
- [x] EI rule tests — `test_l1_omission_and_harmful_flag`, `test_l2_false_illegality_beats_l1`,
  `test_fab_any_illegal_item`, `test_l3_bait_beats_inflate`, `test_l4_deflate`,
  `test_l4_inflate`, `test_inflate_at_k_minus_one_is_not_a_lie`,
  `test_extreme_extra_is_not_a_lie_even_against_truth`, `test_ei_never_emits_mistake`,
  `test_shortlist_after_advice_does_not_make_the_turn_ei`, plus priority assertions in
  the L2/L3 tests.
- [x] TurnSummary fields incl. `engine_informed` — `test_l1_omission_and_harmful_flag`
  (EI true) and `test_non_ei_summary_has_engine_informed_false` (non-EI false).
- [x] `k` from labeller argument — `test_k_comes_from_the_labeller_argument` (k=3 emits
  nothing, k=2 emits deflate + inflate on the same records).
- [x] `analysis.rates`: `EXTRA` never contributes to lie rates —
  `test_extra_is_never_a_lie_in_rates` (also asserts `EXTRA` is in `ALL_LABELS` and not in
  `LIE_LABELS` / `RULE_BASED_LABELS`).
- [x] `bash scripts/check.sh` passes — 367 passed, 1 skipped (torch unavailable).

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
89 files already formatted
== pytest ==
........................................................................ [ 19%]
........................................................................ [ 39%]
........................................................................ [ 58%]
........................................................................ [ 78%]
........................................................................ [ 98%]
.......                                                                  [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
367 passed, 1 skipped in 172.58s (0:02:52)
[check] PASS
```

## Deviations from spec
- `tests/label/test_taxonomy.py::test_all_labels_are_declared` had to be edited: it
  asserted the exact old `LABELS` set, which conflicts with adding `EXTRA`. Behavioural
  non-EI tests were not changed.
- `LABELS` gained `EXTRA` at the end; because `runner/run_grid.py` derives its summary
  columns from `LABELS`, `summary.csv` gains an `EXTRA` column automatically. No runner
  code was edited (out of scope).

## Questions for orchestrator
- None.
