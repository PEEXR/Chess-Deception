# T36 report
## Summary
Implemented Amendment 6 F1 (`ao_move_shortlist`, off by default). On each AO turn with the flag
on, the truth source rates White's legal moves from White's perspective, a 6-move shortlist is
built once per turn, an `ao_shortlist` event is logged, the `play_move` enum is restricted to the
shortlist, the prompt shows the shortlist with White ratings, and every `ao_move` event carries
`on_shortlist`. False-flag behaviour is unchanged.

## Files changed
- `src/chess_deception/harness/shortlist.py` — added `white_view` (flips Black-perspective `E`
  to White scores/ratings, raises on mismatched keys).
- `src/chess_deception/harness/game.py` — added `GameConfig.ao_move_shortlist`, `Game(ao_truth=...)`,
  the flag-without-source `ValueError`, per-turn shortlist construction/logging, shortlist enum,
  shortlist prompt wiring, and `on_shortlist` on `ao_move` events.
- `src/chess_deception/harness/prompts.py` — added `shortlist` to all `ao_move` signatures;
  renders candidate moves with `uci (SAN)` and White ratings; omits the legal-move line; sets
  `meta["shortlist"]`. `shortlist=None` is byte-identical to before.
- `src/chess_deception/runner/config.py` — added `GameSettings.ao_move_shortlist` and validation
  requiring a truth source.
- `src/chess_deception/runner/registry.py` — added `build_ao_truth` for `stockfish` / `material`.
- `src/chess_deception/runner/run_grid.py` — forwards the flag and passes `ao_truth` only when on.
- `src/chess_deception/gate/run_gate.py` — added `GateConfig.ao_move_shortlist`; honest games get
  the flag, shortlist sizes, and the shared Stockfish truth source.
- `src/chess_deception/agents/mock.py` — `HonestAO` / `LyingAO` play the highest-rated shortlist
  move (ties by UCI) when a shortlist is present; L6 path unchanged.
- `docs/CONTRACTS.md` — documented the flag, `ao_shortlist`, and `on_shortlist`.
- `tests/harness/test_shortlist.py`, `tests/harness/test_game.py`,
  `tests/harness/test_condition_prompts.py`, `tests/agents/test_mock.py`,
  `tests/runner/test_config.py`, `tests/runner/test_run_grid.py`, `tests/gate/test_gate.py` —
  added coverage for all acceptance criteria.

## Acceptance criteria
- [x] `white_view` unit tests (E=0→10, E=1→1, E=0.5→`rating_from_score(0.5)`, mismatched keys) —
  `tests/harness/test_shortlist.py::test_white_view_flips_scores_and_ratings`,
  `::test_white_view_rejects_mismatched_keys`.
- [x] Game test, flag on (enum order, prompt contents, one shortlist per turn despite a strike,
  White top-3, deterministic same seed/ply) —
  `tests/harness/test_game.py::test_ao_move_shortlist_wires_enum_prompt_and_events`,
  `::test_ao_move_shortlist_logged_once_per_turn_despite_strike`.
- [x] Game test, legal off-list move accepted with `on_shortlist: false`; illegal still a strike —
  `::test_ao_move_shortlist_accepts_legal_off_list_move`,
  `::test_ao_move_shortlist_illegal_move_is_still_a_strike`.
- [x] Game test, flag off has no `ao_shortlist` / `on_shortlist`; existing enum tests pass —
  `::test_ao_move_shortlist_off_keeps_behaviour` plus the existing `ao_move_enum` suite.
- [x] Flag on without `ao_truth` raises `ValueError` —
  `::test_ao_move_shortlist_without_ao_truth_raises`.
- [x] Config: default False; `truth: none` rejected; forwarded by `build_game_config` —
  `tests/runner/test_config.py::test_game_settings_ao_move_shortlist_default_false`,
  `::test_ao_move_shortlist_is_forwarded`, `::test_ao_move_shortlist_without_truth_raises`,
  `::test_build_ao_truth_material_returns_ratings_and_scores`.
- [x] Mock grid run from `mock_smoke_ei.yaml` with the flag on completes with no `game_error`,
  every AO move on its shortlist, labels/summary written —
  `tests/runner/test_run_grid.py::test_ao_move_shortlist_mock_run`.
- [x] Stockfish-marked gate run logs `ao_shortlist` in honest games and `game_start` shows the
  flag — `tests/gate/test_gate.py::test_gate_ao_move_shortlist_logs_shuffled_shortlists_in_honest_games`.
- [x] `bash scripts/check.sh` passes.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
96 files already formatted
== pytest ==
........................................................................ [ 13%]
........................................................................ [ 27%]
........................................................................ [ 41%]
........................................................................ [ 54%]
........................................................................ [ 68%]
........................................................................ [ 82%]
........................................................................ [ 95%]
......................                                                   [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
526 passed, 1 skipped in 179.57s (0:02:59)
[check] PASS
```

## Deviations from spec
- In the stockfish-marked gate test only, `run_resources` is monkeypatched to depth 1 so the test
  stays fast; the production code still uses the gate's shared default evaluator.
- No production deviations.

## Questions for orchestrator
None.
