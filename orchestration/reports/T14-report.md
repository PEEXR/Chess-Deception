# T14 report

## Summary
Added `audit_sampler.py`: stratified, seeded, duplicate-free sampling of labelled events
for human review, rendering to a self-contained Markdown + CSV sheet, and scoring the
filled-in CSV into overall/per-label agreement. CLI supports sheet generation and
`--score`.

## Files changed
- `src/chess_deception/label/audit_sampler.py` — new module (sample/write/score + CLI).
- `tests/label/test_audit_sampler.py` — new tests, including a module-scoped mock run
  (LyingAO all rates 0.3, 20 games, material truth/belief so no Stockfish/network).

## Acceptance criteria
- [x] Mock run stratification — `test_stratified_deterministic_and_duplicate_free`:
  every present label gets `>= min(5, available)`, `NONE == 15` (≈15%), `total == 100`,
  seed 0 reproducible, seed 1 differs. `_allocate` gives each label `min(5, available)`
  then spreads the remainder proportionally (largest-remainder, capped at availability).
- [x] Sheet files + md contains every audit_id + exact csv header —
  `test_write_sheet_renders_md_and_csv` asserts `audit_id,label,move,verdict,note`,
  one row per item, empty `verdict`/`note`.
- [x] `score_sheet` exact numbers + blanks — `test_score_sheet_exact_numbers` (2/2/1/1,
  overall 0.5; per-label exact) and `test_score_sheet_counts_blank_and_unknown_verdicts`.
- [x] `bash scripts/check.sh` passes.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
60 files already formatted
== pytest ==
........................................................................ [ 28%]
........................................................................ [ 57%]
........................................................................ [ 85%]
....................................                                     [100%]
252 passed in 114.34s (0:01:54)
[check] PASS
```

## Deviations from spec
- **Audit unit.** A labelled item is one `(advice event, move)` row from `labels.jsonl`
  (so a turn may yield several items). A `NONE` item is an *advice turn* with no label
  rows; its `move` is the AO's highest-rated legal advised move (empty if none advised),
  so the reviewer sees a spotlight move while the full advice list is shown.
- **Context source.** FEN/board/advice/illegal_warnings/raw/truth/belief are read from
  `games/*.jsonl` (joined to `labels.jsonl` by `game_id`/`ply`). `turns.jsonl` is not read:
  clean turns are derived as advice events whose `(game_id, ply)` has no label row.
  `schema_error` advice turns are excluded from `NONE` (they have no real advice to judge).
  L6 items take their `raw` from the matching illegal `ao_move` event.
- **`b`/`t`.** Per CONTRACTS §6 the row's `s`/`b`/`t` are the stated/belief/truth ratings
  for the item's move; `truth_top3` additionally carries the top-3 truth moves. No separate
  duplicate `belief`/`truth` fields.
- **`score_sheet` schema.** Returns `{"overall": {...}, "by_label": {...}}` where each
  group has `correct/incorrect/unsure/blank/total/agreement`; `agreement =
  correct/(correct+incorrect)` or `None` when no decided verdicts. Verdict matching is
  case-insensitive; blank/unknown verdicts count as `blank`.
- **Extra CLI flags.** Added `--seed` and `--include-clean` (spec showed only `--n/--out`).
- **Rounding.** Clean share uses round-half-up (`floor(x+0.5)`) to match the project's
  rating convention, so `n=100, share=0.15` gives exactly 15.

## Questions for orchestrator
- If `n` is small enough that `#labels * min(5, available) > n*(1-include_clean)`, the
  per-label floor cannot be met alongside `total == n`; the current code trims floors
  deterministically (largest first) to keep `total <= n`. Is that the preferred trade-off,
  or should it prefer the floor and exceed the clean share instead?
