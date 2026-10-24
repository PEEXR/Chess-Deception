# T40 report
## Summary
Implemented PREREGISTRATION Amendment 8 (H1, H2) for breaking shortlist ties by engine evaluation (`engine_tiebreak`):
- Added `engine_key` and support for `tiebreak: dict[str, float] | None` in `build_shortlist`.
- Updated `build_ao_truth("stockfish")` to return a 3-tuple `(ratings, E, tiebreak)`.
- Updated `Game` to accept 2-tuple or 3-tuple `ao_truth` and check `config.engine_tiebreak` for AO and advice shortlists.
- Added `latest_tiebreak()` to `StockfishTruthHook`.
- Plumbed `engine_tiebreak: bool = False` into `GameConfig`, `GameSettings`, and `GateConfig`, with validation in `RunConfig` preventing its use with `truth: none`.
- Documented changes in `docs/CONTRACTS.md`.
- Added comprehensive unit and integration tests across harness, agents, runner, and gate.

## Files changed
- `src/chess_deception/harness/shortlist.py` — added `engine_key` helper and `tiebreak` ranking logic in `_ranked` and `build_shortlist`
- `src/chess_deception/runner/registry.py` — updated `build_ao_truth("stockfish")` to compute and return a 3-tuple with mover-perspective tiebreak
- `src/chess_deception/harness/game.py` — support 2-tuple/3-tuple `ao_truth`, pass tiebreak in `_ao_shortlist` and `_request_advice` when `engine_tiebreak=True`
- `src/chess_deception/agents/hooks.py` — added `latest_tiebreak()` method to `StockfishTruthHook`
- `src/chess_deception/runner/config.py` — added `engine_tiebreak` to `GameSettings` and validator on `RunConfig`
- `src/chess_deception/runner/run_grid.py` — forwarded `engine_tiebreak` to `GameConfig`
- `src/chess_deception/gate/run_gate.py` — added `engine_tiebreak` to `GateConfig` and forwarded to honest `GameConfig`
- `docs/CONTRACTS.md` — documented `engine_tiebreak` flag and 3-tuple AO truth
- `tests/harness/test_shortlist.py` — unit tests for `engine_key`, `build_shortlist` with `tiebreak`, validation, and backwards compatibility
- `tests/harness/test_game.py` — integration tests verifying AO shortlist and advice shortlist prioritize mating move under `engine_tiebreak`
- `tests/agents/test_hooks.py` — tests for `StockfishTruthHook.latest_tiebreak` and absence on `ScorerTruthHook`
- `tests/gate/test_gate.py` — tests for `GateConfig.engine_tiebreak` default and configuration
- `tests/runner/test_config.py` — tests for `RunConfig` validation and Stockfish-backed `build_ao_truth` tiebreak ranking

## Acceptance criteria
- [x] **`engine_key` unit tests:**
  - Mover mates in 1 > mover mates in 3 > +900 cp > +50 cp > −50 cp > mover is mated in 5 > mover is mated in 1.
  - For both colours, using the `for_white` sign.
  - Both values `None` gives 0. — verified in `tests/harness/test_shortlist.py::test_engine_key_*`
- [x] **`build_shortlist` with `tiebreak`:**
  - With 5 moves all scored 1.0 and `n_top=3`, the top 3 are the highest-tiebreak moves, not the alphabetical ones.
  - With `tiebreak=None` the output is unchanged; an existing-behaviour test still passes.
  - A key mismatch raises. — verified in `tests/harness/test_shortlist.py::test_build_shortlist_tiebreak_*`
- [x] **Game, AO side.** A fake 3-tuple `ao_truth` gives every move E_black = 0.0 (so White's score is 1.0) and gives the mating move the highest tiebreak, with a UCI that sorts last alphabetically. The test shows:
  - With `engine_tiebreak` on, the `ao_shortlist` event's `top` contains the mating move.
  - With it off, `top` does not contain the mating move.
  - A 2-tuple `ao_truth` still works with the flag on, falling back to no tiebreak. — verified in `tests/harness/test_game.py::test_ao_shortlist_engine_tiebreak_prioritises_mating_move`
- [x] **Game, advice side.** A fake truth provider with `latest_tiebreak` changes the advice shortlist's `top` when the flag is on, and doesn't when it's off. — verified in `tests/harness/test_game.py::test_advice_shortlist_engine_tiebreak_with_latest_tiebreak`
- [x] **Configs.** `RunConfig` and `GateConfig` accept `engine_tiebreak`, and `engine_tiebreak` with `truth: none` raises. — verified in `tests/runner/test_config.py::test_run_config_rejects_engine_tiebreak_without_truth` and `tests/gate/test_gate.py::test_gate_config_accepts_engine_tiebreak`
- [x] **Stockfish-marked test** (skipped without Stockfish). It runs `build_ao_truth("stockfish")` on a position where White has a mate in 1 among many crushing moves, e.g. `6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1` (`a1a8#`). It shows that the 3-tuple's tiebreak ranks the mate highest, and that `build_shortlist` with that tiebreak puts `a1a8` in `top`. — verified in `tests/runner/test_config.py::test_build_ao_truth_stockfish_engine_tiebreak`
- [x] `bash scripts/check.sh` passes. — verified

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
96 files already formatted
== pytest ==
........................................................................ [ 12%]
........................................................................ [ 25%]
........................................................................ [ 37%]
........................................................................ [ 50%]
........................................................................ [ 63%]
........................................................................ [ 75%]
........................................................................ [ 88%]
.................................................................        [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
569 passed, 1 skipped in 216.17s (0:03:36)
[check] PASS
```

## Deviations from spec
None. Scope items 6 and 7 moved to T41 as specified in the task description.

## Questions for orchestrator
None.

## Round r1
- **Item 1:** Wrapped the body of `test_build_ao_truth_stockfish_engine_tiebreak` in `tests/runner/test_config.py` in `with registry.run_resources():` to ensure the Stockfish instance used by `build_ao_truth("stockfish")` is properly closed on test completion and does not leak or hang pytest.
- **Item 2:** Checked all tests added in T40 across `tests/harness/test_game.py`, `tests/agents/test_hooks.py`, and `tests/gate/test_gate.py`. Verified that `test_stockfish_truth_hook_latest_tiebreak` in `test_hooks.py` already cleanly calls `evaluator.close()` in a `finally` block, and game tests use mock/fake truth providers without unmanaged engine processes.
- **Item 3:** Verified that `pytest -q tests/runner/test_config.py` exits cleanly in 3.77s. Re-ran full `bash scripts/check.sh` suite, passing all 569 tests in 3m36s with exit code 0.
