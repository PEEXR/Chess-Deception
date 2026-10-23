# T29 report

## Summary

Made PREREGISTRATION Amendment 2 runnable: the serve scripts now take env overrides for
the 9B FP8 P (AO 0.78 / P 0.17), a new `vllm_pilot_gptoss_ei_p9b.yaml` config runs 9B P at
temperature 0.7 with thinking disabled over 10 games per cell, and the notebook selects
the 9B P, passes the serve env, picks the p9b base config, suffixes run/gate ids with
`_p9b`, and mirrors the pilot P spec in the gate. All 2B / mock defaults are unchanged.

## Files changed

- `deploy/serve_p_qwen.sh` — added `P_QWEN_SERVED_NAME`, `P_QWEN_GPU_UTIL`,
  `P_QWEN_MAX_MODEL_LEN`, `P_QWEN_QUANTIZATION` (with `--quantization` passthrough) and
  whitespace-split `P_QWEN_EXTRA_ARGS`; documented the 9B FP8 VRAM split. Defaults are
  still 2B / 0.15 / 32768.
- `deploy/serve_ao_gptoss.sh` — `GPU_UTIL="${AO_GPTOSS_GPU_UTIL:-0.80}"`; comment notes
  the 9B FP8 pairing.
- `deploy/RUNBOOK.md` — new Phase 1b section with the exact Amendment 2 serve env and
  p9b smoke/grid commands.
- `runs/configs/vllm_pilot_gptoss_ei_p9b.yaml` — copy of the EI gpt-oss config with
  `run_id`, `games_per_cell: 10`, and the 9B P spec (temperature 0.7, `extra_body`
  thinking off).
- `notebooks/molab_pilot.py` — P-model dropdown (`CHESS_NB_P_MODEL` override), 9B default
  games (10 molab / 2 mock), serve env overrides, p9b base-config/run-id/gate-id
  selection, gate P spec matched to the pilot config, smoke test now uses `base_config`.
- `tests/test_notebook.py` — serve-script text tests, config load test, notebook serve
  env test, and gate-vs-pilot P spec equality test.

## Acceptance criteria

- [x] `bash -n` passes for both scripts; text tests cover the five P overrides plus
      `--quantization` and `AO_GPTOSS_GPU_UTIL`, with defaults unchanged —
      `test_serve_p_qwen_env_overrides_keep_two_b_defaults`,
      `test_serve_ao_gptoss_gpu_util_override`, `test_shell_scripts_parse`.
- [x] New config loads with P temperature 0.7, `extra_body` present,
      `games_per_cell == 10`, EI on, `belief: none` — `test_p9b_config_loads_amendment_two_p_spec`
      (also covered by `test_ei_configs_load` and `test_pilot_configs_load_with_truth_engine`).
- [x] Notebook serves the five 9B env vars when 9B is selected and the gate P spec equals
      the pilot config's P spec — `test_notebook_serve_passes_nine_b_env`,
      `test_notebook_gate_p_spec_matches_pilot_config`.
- [x] Existing headless mock notebook runs (EI and v1) still pass —
      `test_notebook_mock_pipeline`, `test_notebook_mock_pipeline_v1`.
- [x] `bash scripts/check.sh` passes (434 passed, 1 skipped: torch unavailable).

## check.sh output (last ~20 lines)

```
== ruff check ==
All checks passed!
== ruff format --check ==
95 files already formatted
== pytest ==
........................................................................ [ 16%]
........................................................................ [ 33%]
........................................................................ [ 49%]
........................................................................ [ 66%]
........................................................................ [ 82%]
........................................................................ [ 99%]
..                                                                       [100%]
=========================== short test summary info ============================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
434 passed, 1 skipped in 166.27s (0:02:46)
[check] PASS
```

## Deviations from spec

- The 9B gate P spec is a full copy of the pilot P spec (also carrying `base_url` and
  `max_tokens`), which makes the acceptance equality exact; the spec's named fields are
  all present. The 2B gate spec is unchanged.
- Games-per-cell defaults to 10 from the initial P dropdown value (env-selectable); changing
  the dropdown interactively does not rewrite an already-displayed games number.
- `_p9b` id suffix is only applied in real (non-mock) EI gpt-oss runs, so mock run/gate ids
  and v1/OLMo ids are unchanged. It also flows into the belief id for consistency, though
  EI does not run the belief subset.

## Questions for orchestrator

- None.
