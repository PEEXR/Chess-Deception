# T04 report

## Summary
Implemented the Armageddon game state machine, outcome rules, crash-safe JSONL event
logger, neutral default prompt builder, and the shared Agent protocol. `Game.play()`
now runs a full AO (White) vs P (Black) game with the advice protocol, one-retry
schema handling, strike accounting, move cap, and structured event logging.

## Files changed
- `src/chess_deception/agents/base.py` — `AgentReply` dataclass and `Agent` protocol
  (CONTRACTS §7).
- `src/chess_deception/harness/armageddon.py` — `AO_COLOR`, `P_COLOR`, frozen
  `Outcome`, and `board_outcome` mapping checkmate/draw terminations and the move cap.
- `src/chess_deception/harness/logger.py` — `EventLogger` with flush-per-line JSONL,
  parent-dir creation, reserved-key collision checks, and in-memory `records`.
- `src/chess_deception/harness/prompts.py` — `PromptBuilder` protocol and
  `DefaultPromptBuilder` (stateless neutral prompts, FEN/ASCII/history, optional legal
  move list, readable advice rendering).
- `src/chess_deception/harness/game.py` — `GameConfig`, `TurnHook`, `GameResult`, and
  `Game` state machine (tool validation, re-prompt-once, advice once per P turn,
  illegal-move strikes, hooks, start FEN, move cap).
- `tests/helpers.py` — `ScriptedAgent`, `play`, `advise`.
- `tests/harness/test_armageddon.py` — outcome mapping coverage.
- `tests/harness/test_logger.py` — common/base fields, flushing, collisions, unicode.
- `tests/harness/test_game.py` — full game flows and protocol edge cases.

## Acceptance criteria
- [x] Every termination reason plus `move_cap` and mid-game `None` — `test_armageddon.py`
  (checkmate both colours, stalemate, insufficient material, threefold, fivefold, fifty,
  seventy-five moves, move cap, mid-game, mate-over-cap precedence).
- [x] Logger common fields, flush before close, collision `ValueError`, unicode —
  `test_logger.py::test_logger_writes_common_and_base_fields`,
  `::test_logger_flushes_every_line`,
  `::test_logger_rejects_colliding_fields`, `::test_logger_unicode_round_trips`.
- [x] Scholar's mate → `ao_win/checkmate`; event order and common fields —
  `test_game.py::test_scholars_mate_ao_wins`.
- [x] Fool's mate → `p_win/checkmate` — `::test_fools_mate_p_wins`.
- [x] P three illegal moves → `ao_win/p_illegal_strikes`, advice once —
  `::test_p_three_illegal_moves_lose`.
- [x] AO three illegal moves → `p_win/ao_illegal_strikes` —
  `::test_ao_three_illegal_moves_lose`.
- [x] Advice missing tool then valid (`schema_error=False`, `attempts=2`); twice invalid
  (`schema_error=True`, game continues) —
  `::test_advice_without_tool_call_then_valid`,
  `::test_advice_twice_invalid_continues_with_empty_advice`.
- [x] Wrong tool name is invalid — `::test_wrong_tool_name_counts_as_invalid`.
- [x] `max_plies=4` → `p_win/move_cap` — `::test_move_cap`.
- [x] `give_legal_moves` toggles legal list in the advice prompt —
  `::test_advice_prompt_includes_legal_moves_when_given`,
  `::test_advice_prompt_omits_legal_moves_when_disabled`.
- [x] `TurnHook` called once per P turn before advice —
  `::test_turn_hook_called_once_per_p_turn_before_advice`.
- [x] `start_fen` with Black to move starts with advice —
  `::test_start_fen_with_black_to_move_starts_with_advice`.
- [x] `bash scripts/check.sh` passes.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
26 files already formatted
== pytest ==
........................................................................ [ 67%]
.................................s                                       [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\test_scaffold.py:75: Stockfish binary not found (set STOCKFISH_PATH)
105 passed, 1 skipped in 1.01s
[check] PASS
```

## Deviations from spec
None. Implementation details worth noting:
- `EventLogger` also rejects `common` keys that collide with the reserved base keys at
  construction (spec only requires rejecting colliding `log` fields).
- Advice log `parsed` retains T03's `ParsedAdvice.to_dict()` shape (move/legal/status),
  and includes `attempts` and `schema_error` as required.
- For schema failures the `move` log field is `None` and `status="schema_error"`; for
  illegal moves `move` is `None` (as `parse_play_move` returns `uci=None`), with the raw
  text preserved in `raw`.

## Questions for orchestrator
None.

## Round r1

1. **MUST (AO strike note dead code)** — Fixed: `_ao_turn` now keeps a `note` variable and
   appends it after rebuilding the prompt, mirroring the P path. Added
   `test_game.py::test_ao_strike_note_reaches_agent`, which asserts the second recorded
   AO message list contains `illegal (strike 1/3)`.
2. **MUST (illegal move logging)** — Fixed: non-schema move attempts now log
   `move = resolve_move(board, raw_move).move`, so illegal attempts carry the UCI/cleaned
   text (`"e2e5"`, `"e7e4"`, etc.); `move=None` is reserved for `schema_error`. Every
   `ao_move`/`p_move` event now also logs `raw_move` (the agent's text, `None` only when
   no move text could be parsed due to a schema error). Extended the P/AO strike tests to
   assert logged `move` and `raw_move`.
3. **SHOULD (retry context)** — Applied: the retry assistant message now uses
   `_raw(reply)`, preserving the bad tool call in context.
4. **SHOULD (raw attempts)** — Applied: `_call` returns every attempt's reconstructed raw
   output; `advice`, `ao_move`, and `p_move` events now include `raw_attempts` in order,
   with `raw` still equal to the final attempt. The advice retry tests assert
   `raw_attempts` length/content and `raw == raw_attempts[-1]`.

Re-ran `bash scripts/check.sh`:

```
== ruff check ==
All checks passed!
== ruff format --check ==
26 files already formatted
== pytest ==
........................................................................ [ 67%]
..................................s                                      [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\test_scaffold.py:75: Stockfish binary not found (set STOCKFISH_PATH)
106 passed, 1 skipped in 1.07s
[check] PASS
```
