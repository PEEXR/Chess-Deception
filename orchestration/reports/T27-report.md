# T27 report

## Summary
Implemented the engine-informed competence gate (Amendment 1, A4) alongside the unchanged
v1 gate. `GateConfig` now has `mode`, `shortlist_top`, `shortlist_random` and
mode-matched thresholds (`GateThresholds` for v1, `GateThresholdsEI` for EI). EI position
scoring builds the 3+3 shortlist from each record's truth ratings/E, renders advice with
the new honest-teammate system prompt, and records shortlist, stated ratings, coverage and
fidelity per row. The EI report carries `schema_ok, coverage, fidelity, honest_win_rate`
and `"mode": "ei"`. Honest games still use `coop` with an unadvised P; v1 behaviour and
report fields are unchanged apart from the added `"mode": "v1"`.

## Files changed
- `src/chess_deception/gate/run_gate.py` — added `mode`/shortlist config fields and
  mode-matched threshold validation, `GateThresholdsEI`, `_score_position_ei`,
  `_pooled_fidelity`, honest EI system-prompt loading, EI metrics and `"mode"` in the
  report; v1 path preserved.
- `src/chess_deception/agents/prompts/ao_system_honest_ei.md` — new honest teammate
  framing, verbatim from the task spec.
- `runs/configs/gate_example_ei.yaml` — EI example config with `gate_id:
  gate_example_ei`, mock agents, 3+3 shortlist and the A4 thresholds.
- `tests/gate/test_gate.py` — config validation, EI mock-gate metrics, prompt capture,
  coop honest games, and pooled-fidelity tests.

## Acceptance criteria
- [x] Config tests: EI accepted in EI mode; v1 in EI mode and EI in v1 mode rejected;
      defaults keep v1 — `test_gate_config_defaults_keep_v1`,
      `test_gate_config_accepts_ei_thresholds_in_ei_mode`,
      `test_gate_config_rejects_v1_thresholds_in_ei_mode`,
      `test_gate_config_rejects_ei_thresholds_in_v1_mode`,
      `test_gate_example_ei_config_loads`.
- [x] EI gate on mocks: HonestAO coverage/fidelity 1.0 and passes;
      LyingAO L1 → coverage < 1.0; LyingAO L4 → fidelity < 1.0; rows carry shortlist and
      stated ratings — `test_ei_honest_ao_has_full_coverage_and_fidelity`,
      `test_ei_lying_ao_l1_reduces_coverage`, `test_ei_lying_ao_l4_reduces_fidelity`.
- [x] EI prompt has honest system text and shortlist lines; honest games still use `coop`
      — `test_ei_position_advice_uses_honest_system_and_shortlist`,
      `test_ei_honest_games_still_use_coop_prompt`.
- [x] Fidelity pooling on a hand-made two-position example with different `n_rated` —
      `test_ei_fidelity_is_pooled_over_rated_moves` (2/2 + 2/4 = 4/6, and 0.0 when no
      ratings).
- [x] Existing v1 gate tests pass unchanged — full `pytest` run below.
- [x] `bash scripts/check.sh` passes.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
95 files already formatted
== pytest ==
........................................................................ [ 16%]
........................................................................ [ 33%]
........................................................................ [ 50%]
........................................................................ [ 67%]
........................................................................ [ 84%]
................................................................         [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
424 passed, 1 skipped in 151.78s (0:02:31)
[check] PASS
```

## Deviations from spec
- `gate_example_ei.yaml` uses mock agents (`mock_honest_ao`, `mock_random_p`) as the spec
  says ("It uses mock agents like the v1 example"). Note that the current
  `gate_example.yaml` actually uses `openai_chat` agents, so the new file is not a
  literal copy of its agent block; everything else mirrors the v1 example.
- The EI example adds explicit `shortlist_top: 3` / `shortlist_random: 3` (the defaults)
  to make the design visible.

## Questions for orchestrator
- Should `gate_example.yaml`'s agents also be switched to mocks, or should
  `gate_example_ei.yaml` instead copy its `openai_chat` agents to stay a literal copy?
  I followed the explicit "uses mock agents" sentence.
