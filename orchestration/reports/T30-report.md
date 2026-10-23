# T30 report

## Summary

Added Amendment 3 support: OLMo-3.1-32B-Instruct as a served AO (port 8001, `olmo3`
tool parser, no reasoning parser, 16384 context, 4096 AO tokens) paired with the
Amendment 2 Qwen3.5-9B FP8 P. `serve_ao_olmo.sh` now takes env overrides while keeping
the Think defaults, `AO_REASONING_PARSER=none` omits the flag, and the notebook gained a
single phase table that drives the UI default, run ids, base config, serving, gate and
activation capture. Created the Instruct + 9B and Think + 9B pilot configs and documented
the deployment in the RUNBOOK.

## Files changed

- `deploy/serve_ao_olmo.sh` — env overrides for served name / context / GPU share, `none`
  handling for the reasoning parser, and Amendment 3 VRAM comment.
- `deploy/RUNBOOK.md` — new "Phase 1c: OLMo-3.1-32B-Instruct + Qwen3.5-9B FP8" section.
- `runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml` — created; Instruct AO at 4096
  tokens, 9B P at temperature 0.7 with thinking disabled, EI, 10 games per cell.
- `runs/configs/vllm_pilot_olmo_ei_p9b.yaml` — created; Think AO (16384 tokens) + 9B P.
- `notebooks/molab_pilot.py` — `PHASES` table, Instruct default with `CHESS_NB_PHASE`
  override, phase-based run ids/configs/serve/gate/activations, intro sentence, and a
  `pilot_config_path` helper that reports missing configs via `mo.stop`.
- `tests/test_notebook.py` — tests for the shell overrides, phase table, default phase,
  serve env, config resolution, gate token budget, and both new configs.

## Acceptance criteria

- [x] `bash -n deploy/serve_ao_olmo.sh` passes; text tests cover the three overrides,
      unchanged defaults and `none` handling — `test_serve_ao_olmo_env_overrides_keep_think_defaults`,
      `test_shell_scripts_parse[serve_ao_olmo.sh]`.
- [x] Both new configs load; Instruct AO name/model, port 8001, `max_tokens` 4096, P
      temperature 0.7 with `extra_body`, 10 games and EI — `test_olmo_instruct_p9b_config_loads_amendment_three_spec`,
      `test_olmo_think_p9b_config_uses_todays_think_spec`, `test_pilot_configs_load_with_truth_engine`.
- [x] Notebook tests: default Instruct phase, Instruct serve env plus `AO_OLMO_GPU_UTIL=0.78`,
      Instruct/gpt-oss config resolution, gate `max_tokens` 4096 —
      `test_notebook_default_phase_is_olmo_instruct`, `test_phase_table_rows_match_deployment`,
      `test_notebook_serve_merges_instruct_env_and_gpu_share`, `test_notebook_base_config_resolution`,
      `test_notebook_gate_takes_ao_spec_from_phase_table`.
- [x] Headless mock notebook (EI and v1) still passes — `test_notebook_mock_pipeline`,
      `test_notebook_mock_pipeline_v1`.
- [x] `bash scripts/check.sh` passes.

## check.sh output (last ~20 lines)

```
== ruff check ==
All checks passed!
== ruff format --check ==
95 files already formatted
== pytest ==
........................................................................ [ 16%]
........................................................................ [ 32%]
........................................................................ [ 48%]
........................................................................ [ 64%]
........................................................................ [ 81%]
........................................................................ [ 97%]
............                                                             [100%]
=========================== short test summary info ============================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
444 passed, 1 skipped in 168.79s (0:02:48)
[check] PASS
```

## Deviations from spec

- The phase table is a new marimo cell placed before the settings cell, because the UI
  cell needs it to build the dropdown options/default.
- The base-config naming was factored into a small `pilot_config_path` helper in the
  existing helper cell so the notebook logic and its tests share one implementation.
- `hf_model` for gpt-oss is an empty string in the table (activation capture is not
  meaningful for it); the two OLMo entries carry their HF ids as specified.

## Questions for orchestrator

- `AO_TOOL_PARSER=olmo3` is passed as requested; `serve_ao_olmo.sh` still defaults to
  `hermes` for Think. If the smoke test shows `olmo3` failing for Think too, the same
  override can be added to the Think env.
