# T28 report

## Summary

Added EI run configs and made the molab notebook engine-informed by default, with the
v1 design still selectable via the `Design` dropdown or `CHESS_NB_DESIGN=v1`. EI skips
the belief subset, fixes `k = 3`, uses the EI gate metrics, and writes EI-suffixed run,
gate and output paths. Added headless EI and v1 notebook tests.

## Files changed

- `runs/configs/mock_smoke_ei.yaml` — new mock EI config (`engine_informed`, shortlist 3+3, `belief: none`, `label_k: 3`, `truth: material`).
- `runs/configs/vllm_pilot_gptoss_ei.yaml` — new gpt-oss EI pilot config.
- `runs/configs/vllm_pilot_olmo_ei.yaml` — new OLMo EI pilot config.
- `notebooks/molab_pilot.py` — design selector and `settings["design"]`/`is_ei`; design-aware threshold UI and note; EI base configs, run IDs and paths; EI gate YAML; EI belief bypass with `prereg_k.json`; EI analysis uses the pilot dir only.
- `tests/test_notebook.py` — `test_ei_configs_load`; EI default mock pipeline test; separate v1 mock pipeline test; shared mock-run helpers.
- `tests/runner/test_config.py` — made the pilot-config truth-engine test EI-aware (`belief: none`, `label_k: 3`) because it parametrizes over all `vllm_pilot*.yaml` including the new EI files. This file is outside the task's listed files but the existing assertion contradicted the required EI configs.

## Acceptance criteria

- [x] `test_ei_configs_load` — three EI configs load with `engine_informed`, `belief == "none"`, `label_k == 3`; v1 configs still `engine_informed False` with their original belief sources.
- [x] `test_notebook_mock_pipeline` (default EI) — exits 0; gate report `mode == "ei"` with exactly `schema_ok, coverage, fidelity, honest_win_rate`; pilot `results.jsonl` exists; event logs contain `shortlist`; `prereg_k.json` has `k == 3`, `design == "ei"`, `recommended_k == null`; pilot config `label_k == 3`; no `belief/reliability.json`; zip/audit/report checks pass.
- [x] `test_notebook_mock_pipeline_v1` — `CHESS_NB_DESIGN=v1` exits 0; belief reliability file exists; `prereg_k.json` k feeds the pilot `label_k`; zip/audit/report checks pass. Marked `slow`.
- [x] Existing notebook structure tests pass (button rendering, belief before pilot, serve order, downloads).
- [x] `uv run marimo check notebooks/molab_pilot.py` is clean.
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
....................................................................     [100%]
=============================== short test summary info ================================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
428 passed, 1 skipped in 167.76s (0:02:47)
[check] PASS
```

## Deviations from spec

- Touched `tests/runner/test_config.py` (not in Files to touch) to make an existing
  parametrized test accept the new EI pilot configs. Without this, `check.sh` fails
  because the old test required `belief == "honest_query"` for every `vllm_pilot*.yaml`.
- In EI mode the threshold UI note uses the spec's text verbatim without backticks around
  the doc path; the v1 note keeps its original backticked wording so the existing
  notebook ordering test still matches.
- EI configs omit `belief_samples` rather than carrying an irrelevant value; pydantic
  defaults it and validation passes.

## Questions for orchestrator

- None.
