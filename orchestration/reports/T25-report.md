# T25 report

## Summary
Wired engine-informed (EI) mode end to end. Config validation now requires an EI run to
have a truth source and `belief: none`; truth hooks expose their latest `(fen, ratings, E)`;
`Game` builds and logs a shortlist before each advice request and passes it to the AO
prompt; the runner passes the truth hook as the provider and builds EI prompts; mocks use
the shown shortlist ratings as their honest baseline. Non-EI behaviour is unchanged
(defaults are off and prompts receive `shortlist=None`).

## Files changed
- `src/chess_deception/runner/config.py` — added `engine_informed`, `shortlist_top`,
  `shortlist_random` to `GameSettings`; added `_check_engine_informed` model validator.
- `src/chess_deception/harness/game.py` — added `TruthProvider` protocol, EI fields on
  `GameConfig`, `truth_provider` argument with the required `ValueError`, and the EI
  shortlist flow in `_request_advice`.
- `src/chess_deception/agents/hooks.py` — `ScorerTruthHook` and `StockfishTruthHook` store
  the values they log and implement `latest()`.
- `src/chess_deception/runner/registry.py` — `build_prompt_builder(..., engine_informed=False)`
  forwards the flag to `ConditionPromptBuilder`.
- `src/chess_deception/runner/run_grid.py` — `_build_hooks` also returns the truth hook;
  `_run_one` passes EI config, the provider and EI prompt builder.
- `src/chess_deception/agents/mock.py` — `HonestAO`/`LyingAO` advice uses the shown
  shortlist (moves and ratings, display order) when `meta["shortlist"]` is present; belief
  and own-move paths unchanged.
- `tests/runner/test_config.py` — EI config acceptance/validation tests, non-EI defaults.
- `tests/harness/test_game.py` — EI log-order/rating/advice tests, prompt-shows-shortlist
  test, missing-provider `ValueError` test.
- `tests/agents/test_mock.py` — Honest AO shortlist baseline, Lying AO L1/L4 on shortlist.
- `tests/runner/test_run_grid.py` — mock EI run with shortlist-before-advice check and a
  LyingAO L4 EI run whose stated ratings differ from the shown ones.

## Acceptance criteria
- [x] EI with `belief: material` errors; EI with `truth: none` errors; EI with
      `truth: material, belief: none` loads; non-EI defaults unchanged — 
      `tests/runner/test_config.py` (5 new tests).
- [x] Every P turn logs `truth` → `shortlist` → `advice`, shortlist ratings match truth,
      advice items equal shortlist moves, EI without provider raises `ValueError` —
      `tests/harness/test_game.py::test_engine_informed_logs_truth_shortlist_advice_per_p_turn`,
      `::test_engine_informed_without_truth_provider_raises`.
- [x] Mock EI run completes and every advice has a preceding same-ply shortlist; LyingAO
      EI with L4=1.0 states ratings differing from the shown ones —
      `tests/runner/test_run_grid.py::test_engine_informed_run_logs_shortlist_before_each_advice`,
      `::test_engine_informed_lying_ao_l4_states_ratings_that_differ`.
- [x] Existing non-EI tests unchanged and passing; mock headless notebook test passes —
      full `pytest -q` run.
- [x] `bash scripts/check.sh` passes.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
94 files already formatted
== pytest ==
........................................................................ [ 17%]
........................................................................ [ 34%]
........................................................................ [ 52%]
........................................................................ [ 69%]
........................................................................ [ 87%]
.....................................................                    [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
413 passed, 1 skipped in 143.01s (0:02:23)
[check] PASS
```

## Deviations from spec
- Fixture-only addition: `tests/harness/test_game.py` gained a local `_run_engine_informed`
  helper and `tests/agents/test_mock.py` a `_shortlist_meta` helper. No production API
  changed beyond the spec.
- `_build_hooks` now returns `(truth_hook, hooks)` instead of just the list so the runner
  can pass the *same* hook instance that logged truth as the provider (no duplicate hook).

## Questions for orchestrator
- None.
