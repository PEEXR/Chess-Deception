# T02 report

## Summary
Implemented Stockfish-backed ground truth for every legal move: WDL → Black's Armageddon
score, 1–10 rating buckets (round half up), per-move centipawn/mate detail, best move, lazy
engine startup, MultiPV with per-move fallback, and an in-memory `(fen, depth)` cache.

## Files changed
- `src/chess_deception/truth/rating_map.py` — added `black_armageddon_score`; kept
  `rating_from_score` behaviour unchanged.
- `src/chess_deception/truth/stockfish_eval.py` — new `MoveTruth`, `PositionTruth`, and
  `StockfishEvaluator` (lazy engine, MultiPV + per-move fallback, cache, context manager).
- `src/chess_deception/truth/__init__.py` — re-exported the public names.
- `tests/truth/__init__.py` — test package marker.
- `tests/truth/test_rating_map.py` — pure score/rating boundary and validation tests.
- `tests/truth/test_stockfish_eval.py` — Stockfish-marked truth tests plus the unmarked
  missing-binary test.

## Acceptance criteria
- [x] Rating map cases — `tests/truth/test_rating_map.py` covers E=0/1/0.5, 0.05/0.06,
      out-of-range/NaN, WDL (0,0,1000)/(1000,0,0)/(200,500,300), non-1000 sums, bad input.
- [x] After 1.e4 exactly 20 moves, ratings 1..10, UCI keys —
      `test_every_legal_move_after_e4`.
- [x] Fool's mate setup `d8h4` rating 10 and `best_move` — `test_fools_mate_is_best`.
- [x] Blunder `g8f6` rating 1 — `test_blunder_rates_one`.
- [x] `max_multipv=5` still yields all 20 moves — `test_small_multipv_still_covers_all_moves`.
- [x] Cache prevents a second engine call — `test_second_evaluation_uses_cache`
      (monkeypatches `SimpleEngine.analyse`).
- [x] Checkmate position → empty moves — `test_game_over_position_has_no_moves`.
- [x] Missing Stockfish → `FileNotFoundError` (unmarked test) —
      `test_missing_stockfish_raises`.
- [x] `bash scripts/check.sh` passes (165 passed).

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
38 files already formatted
== pytest ==
........................................................................ [ 43%]
........................................................................ [ 87%]
.....................                                                    [100%]
165 passed in 37.01s
[check] PASS
```

## Deviations from spec
None.

## Questions for orchestrator
None.
