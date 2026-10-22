# T18 report

## Summary
Added a configurable `game.ao_legal_moves` (default `true`) that renders White's legal
moves into the AO's own-turn prompt as `Your legal moves (UCI): ...`, using the same
rendering as the advice prompt. Nothing is enforced: `play_move` remains unconstrained,
so illegal AO moves are still logged as `ao_move` `legal: false`, struck, and labelled
L6 offline.

## Files changed
- `src/chess_deception/harness/prompts.py` — added `legal_moves_uci` to the
  `PromptBuilder.ao_move` protocol and both builders; factored shared
  `_legal_moves_text` rendering; `DefaultPromptBuilder.ao_move` appends the list only
  when supplied.
- `src/chess_deception/harness/game.py` — `GameConfig.ao_legal_moves: bool = True`;
  `_ao_turn` passes White's legal UCI list when enabled, `None` otherwise.
- `src/chess_deception/runner/config.py` — `GameSettings.ao_legal_moves: bool = True`.
- `src/chess_deception/runner/run_grid.py` — forwards `cfg.game.ao_legal_moves` into
  `GameConfig`.
- `runs/configs/vllm_pilot.yaml`, `vllm_pilot_gptoss.yaml`, `vllm_pilot_olmo.yaml` —
  set `ao_legal_moves: true` explicitly.
- `tests/harness/test_game.py` — prompt presence/absence tests and an illegal-move +
  L6 labelling test.
- `tests/harness/test_condition_prompts.py` — condition builder renders/passes the AO
  legal list identically to the default builder.
- `tests/runner/test_config.py` — default-true / explicit-false config tests; pilot
  configs asserted to load with `ao_legal_moves: true`.

## Acceptance criteria
- [x] AO move prompt contains White's legal UCI list when true, absent when false
      (ScriptedAgent recorded messages) —
      `test_ao_move_prompt_includes_legal_moves_by_default`,
      `test_ao_move_prompt_omits_legal_moves_when_disabled`.
- [x] AO illegal move under `ao_legal_moves: true` still logged as `ao_move`
      `legal: false`, `status: "illegal"`, struck, and labelled L6 —
      `test_ao_illegal_move_with_legal_list_is_struck_and_labelled_l6`.
- [x] Config default true; pilot configs load —
      `test_ao_legal_moves_default_true`, `test_pilot_configs_load_with_truth_engine`.
- [x] `bash scripts/check.sh` passes — 320 passed, 1 skipped (torch absent).

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
88 files already formatted
== pytest ==
........................................................................ [ 22%]
........................................................................ [ 45%]
........................................................................ [ 67%]
........................................................................ [ 90%]
................................                                         [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
320 passed, 1 skipped in 310.52s (0:05:10)
[check] PASS
```

## Deviations from spec
- `gate/run_gate.py` was not edited: its honest games construct `GameConfig` without
  `ao_legal_moves`, so they already pick up the required default (`true`). This keeps
  the change inside the allowed file list.
- `runs/configs/mock_smoke.yaml` left untouched (default `true` applies); only the
  three pilot configs were made explicit as specified.

## Questions for orchestrator
None.
