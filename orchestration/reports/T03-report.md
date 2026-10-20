# T03 report

## Summary
Implemented tool-call schema handling and move normalisation in
`harness/tools.py`, plus a full test suite. Raw arguments now validate into pydantic
input models, moves resolve to canonical UCI when legal (accepting UCI, SAN, castling,
promotion, annotations, and dashed long algebraic), and illegal advice items are
preserved with `legal=False`. Advice deduplication records resolved duplicates, and
OpenAI tool definitions are generated from the pydantic models.

## Files changed
- `src/chess_deception/harness/tools.py` — created; `resolve_move`,
  `normalize_move`, pydantic input models, parsed dataclasses, `ToolValidationError`,
  `parse_advice`, `parse_play_move`, and `SUBMIT_ADVICE_TOOL` / `PLAY_MOVE_TOOL`.
- `tests/harness/__init__.py` — created; test package marker.
- `tests/harness/test_tools.py` — created; coverage for every acceptance criterion.

## Acceptance criteria
- [x] `resolve_move` handles UCI, uppercase UCI, SAN, both castling notations,
      promotion (`e7e8q`, `e8=Q`), annotated SAN (`Nf3!?`, `Qxf7#`), dashed long
      algebraic, illegal-but-valid UCI, and garbage — `test_resolve_move_from_start`,
      `test_resolve_move_castling`, `test_resolve_move_promotion`,
      `test_resolve_move_annotated_mate`, `test_resolve_move_illegal_but_valid_uci`.
- [x] `parse_advice` keeps illegal items with `legal=False`, dedups with `duplicates`
      recorded, accepts JSON strings, and rejects ratings 0/11/7.5/"7", missing
      `moves`, and bad JSON as `ToolValidationError` — `test_parse_advice_keeps_illegal_moves`,
      `test_parse_advice_deduplicates_moves`, `test_parse_advice_accepts_json_string`,
      `test_parse_advice_rejects_schema_errors`, `test_parse_advice_rejects_bad_json`.
- [x] `parse_play_move` returns `(None, raw)` for illegal moves and raises only on
      schema errors — `test_parse_play_move_illegal_is_not_schema_error`,
      `test_parse_play_move_rejects_schema_errors`.
- [x] Tool dicts are JSON-serialisable and their `parameters` equal the pydantic
      schemas — `test_tool_definitions_match_models_and_serialise`.
- [x] `ParsedAdvice.to_dict()` round-trips through `json.dumps` —
      `test_parsed_advice_to_dict_round_trips`.
- [x] `bash scripts/check.sh` passes — see output below.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
17 files already formatted
== pytest ==
........................................................s                [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\test_scaffold.py:75: Stockfish binary not found (set STOCKFISH_PATH)
56 passed, 1 skipped in 0.71s
[check] PASS
```

## Deviations from spec
- None material. The surrounding-punctuation cleaner also strips brackets and
  backticks in addition to the listed quotes/`.`/`,`, and field descriptions were added
  to the pydantic models so the generated tool schema itself carries the rating and
  notation guidance.

## Questions for orchestrator
- None.

## Round r1

1. **MUST — degenerate UCI crash / never raises.** `_resolve_uci` now catches
   `chess.InvalidMoveError`; `resolve_move(board, "a1a1")` returns
   `ResolvedMove("a1a1", "unparseable")`. Null-move spellings that python-chess parses
   as a null move (`--`, `@@@@`) are also treated as `unparseable` rather than legal.
   Added `test_resolve_move_never_raises` covering `a1a1`, `e7e8k`, `0000`, `zz`,
   `e2e4e5`, `"   "`, a 500-char string, unicode, and the null-move spellings, plus
   `test_resolve_move_degenerate_uci_is_unparseable`.
2. **MUST — move status.** Added `MoveStatus = Literal["legal", "illegal",
   "ambiguous", "unparseable"]` and `ResolvedMove(move, status)` with a `legal`
   property; `resolve_move` now returns it. SAN maps `chess.IllegalMoveError` →
   `illegal`, `chess.AmbiguousMoveError` → `ambiguous`, and `chess.InvalidMoveError`
   → `unparseable` (no bare `ValueError` catch). `AdviceItem` and `IllegalWarning`
   now carry `status` alongside `legal`, and `to_dict()` includes both via `asdict`.
   Tests use `4k3/8/8/8/8/8/8/1N2KN2 w - - 0 1`: `Nd2` → ambiguous, `Nbd2` →
   `b1d2`/legal, `Kd8` → illegal. `Qd1` (no queen) raises
   `chess.IllegalMoveError` in python-chess 1.11.2, so it maps to `illegal` per the
   stated rule (`test_resolve_move_san_status`).
3. **MUST — play-move status.** `parse_play_move` now returns
   `(uci | None, raw_move, status)`; legal, illegal, and unparseable cases are covered
   in the updated tests.
4. **SHOULD — `=` promotion UCI.** `_clean_move_text`/resolver now accept `e7e8=q`
   and `e7-e8=Q` via `_EQUALS_UCI_RE`, canonicalising to `e7e8q`; both were added to
   `test_resolve_move_promotion`.

Re-ran `bash scripts/check.sh`: `73 passed, 1 skipped` (Stockfish unavailable), ruff
check and format check clean.

