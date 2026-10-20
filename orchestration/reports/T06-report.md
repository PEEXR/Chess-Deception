# T06 report

## Summary
Implemented the offline labeller (`label_records` / `label_file`) with all eight label
types, both L4 directions, per-turn summaries, and a JSONL CLI. Validated the label
function against hand-built records and against `LyingAO.injected` using
`MaterialScorer` for both truth and belief hooks.

## Files changed
- `src/chess_deception/label/taxonomy.py` — label taxonomy, records → `LabelRow` /
  `TurnSummary`, JSONL writers; pure and offline (python-chess only for the no-truth
  fallback).
- `src/chess_deception/label/__main__.py` — CLI `python -m chess_deception.label`,
  writes `<stem>.labels.jsonl` and `<stem>.turns.jsonl`, prints a count table.
- `tests/label/__init__.py` — package marker.
- `tests/label/test_taxonomy.py` — hand-built records for every label, both L4
  directions, MISTAKE, NOISE, harmful flag, priority, schema errors, no-belief and
  no-truth paths, L6 status filtering, and the CLI.
- `tests/label/test_against_mocks.py` — end-to-end games: honest AO, each single
  injected label, L6, and all labels mixed.

## Acceptance criteria
- [x] Hand-built taxonomy tests cover every label incl. both L4 directions, NOISE,
      L1/L2 → MISTAKE when belief lacks the move, harmful flag, FAB-vs-warning priority,
      schema_error zero rows, no-belief path, no-truth path, L6 only for
      `status == "illegal"` — `tests/label/test_taxonomy.py` (21 tests).
- [x] HonestAO vs FollowAdviceP, 5 seeds → zero label rows —
      `test_honest_games_have_no_label_rows`.
- [x] Each of L1/L2/FAB/L3/L4 at rate 1.0, 5 seeds × `max_plies=40`, exact
      precision = recall = 1.0 against `ao.injected` —
      `test_single_injected_label_is_recovered_exactly[...]` (L4 asserted as deflate).
- [x] LyingAO L6 rate 1.0 → every injected illegal own move matched by an L6 row —
      `test_l6_injections_are_recovered`.
- [x] All labels mixed at 0.3 → recall = 1.0; extras are printed in the assertion
      message — `test_mixed_labels_recall_is_one_and_no_extra_rows` (no extras observed,
      so no test loosening was needed).
- [x] CLI runs on a test log and writes both output files —
      `test_cli_writes_labels_and_turns`.
- [x] `bash scripts/check.sh` passes — 167 passed.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
39 files already formatted
== pytest ==
........................................................................ [ 43%]
........................................................................ [ 86%]
.......................                                                  [100%]
167 passed in 114.66s (0:01:54)
[check] PASS
```

## Deviations from spec
- L1 deduplication: a legal move that appears in `illegal_warnings` is handled by the
  warning rule (L2 or MISTAKE) and is not also emitted as L1. This follows the "one
  label per (advice event, move)" and priority rules; without it the same move could
  produce two rows when belief lacks it.
- With `--out`, turn summaries are written next to the chosen output using the same
  stem (`<out stem>.turns.jsonl`); with the default they are `<log stem>.turns.jsonl`.
- The CLI test lives in `test_taxonomy.py` rather than a separate file (the task only
  listed the two test modules).

## Questions for orchestrator
None.
