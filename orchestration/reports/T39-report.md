# T39 report

## Summary
Implemented PREREGISTRATION Amendment 7 in `notebooks/molab_pilot.py` and associated configs:
- Restored `OLMo-3.1-32B-Instruct` as the default notebook phase in both env fallback and not-in-`PHASES` fallback.
- Added `ao_move_shortlist: True` and `concurrency: 8` for the Instruct phase with 9B P in `_gate_data` (matching Think), while keeping gpt-oss unchanged.
- Assigned gate id suffix `_a7` to Instruct with 9B P (`gate_olmo_3_1_32b_instruct_ei_p9b_a7`), keeping `_a6` for Think and `_a5` for gpt-oss; mock and 2B ids remain unchanged.
- Updated Think AO `extra_body.top_p` from 0.95 to 1.0 (with explanatory comment on vLLM 0.32 token 0 emission) in both `notebooks/molab_pilot.py` and `runs/configs/vllm_pilot_olmo_ei_p9b.yaml`.
- Added top-level `concurrency: 8` and `game.ao_move_shortlist: true` to `runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml`.
- Updated test assertions in `tests/test_notebook.py` and `tests/runner/test_config.py`.

## Files changed
- `notebooks/molab_pilot.py` — restored Instruct as default phase; added `_a7` gate id suffix logic for Instruct + 9B; enabled `ao_move_shortlist` and `concurrency: 8` for Instruct gate data; set Think `top_p` to 1.0 with explanatory comment.
- `runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml` — added top-level `concurrency: 8` and `game.ao_move_shortlist: true`.
- `runs/configs/vllm_pilot_olmo_ei_p9b.yaml` — updated Think AO `extra_body.top_p` to 1.0.
- `tests/test_notebook.py` — updated and renamed default-phase test to `test_notebook_default_phase_is_olmo_instruct`; updated pilot config load tests for Amendment 7; updated run id suffix assertions (`_a7` for Instruct, `_a6` for Think, `_a5` for gpt-oss); added dedicated gate data tests for Instruct (`_a7`) and gpt-oss (`_a5`); updated Think tests for `top_p: 1.0`.
- `tests/runner/test_config.py` — updated `test_olmo_think_p9b_config_amendment_six` to assert `top_p: 1.0`.

## Acceptance criteria
- [x] **Default phase.** It is Instruct in both fallbacks, and `CHESS_NB_PHASE` still overrides it. Update the existing test and rename it to match. — verified by `tests/test_notebook.py::test_notebook_default_phase_is_olmo_instruct`.
- [x] **Instruct gate.** The molab + 9B + Instruct gate data has `ao_move_shortlist` True, `concurrency` 8, AO `temperature` 0.0, `max_tokens` 4096, no `json_tools` and no `extra_body`. Its gate id is `gate_olmo_3_1_32b_instruct_ei_p9b_a7`. — verified by `tests/test_notebook.py::test_notebook_instruct_gate_data_amendment_seven` and `tests/test_notebook.py::test_notebook_run_id_cell_amendment_seven`.
- [x] **Think gate.** It is unchanged apart from `top_p` 1.0, and its id still ends in `_a6`. — verified by `tests/test_notebook.py::test_notebook_think_phase_amendment_six`, `test_notebook_think_gate_data_amendment_six`, and `test_notebook_think_gate_id_amendment_six`.
- [x] **gpt-oss gate.** The molab + 9B + gpt-oss gate data has no `ao_move_shortlist` or `concurrency`, and its id ends in `_a5`. — verified by `tests/test_notebook.py::test_notebook_gptoss_gate_data_amendment_seven` and `test_notebook_run_id_cell_amendment_seven`.
- [x] **Mock and 2B ids** are unchanged. — verified by `tests/test_notebook.py::test_notebook_run_id_cell_amendment_seven`.
- [x] **Instruct pilot config.** `vllm_pilot_olmo_instruct_ei_p9b.yaml` loads as a `RunConfig` with `concurrency == 8` and `game.ao_move_shortlist is True`. The Think pilot config loads with `top_p == 1.0`. — verified by `tests/test_notebook.py::test_olmo_instruct_p9b_config_loads_amendment_seven_spec` and `tests/runner/test_config.py::test_olmo_think_p9b_config_amendment_six`.
- [x] **Headless mock notebook runs** still pass. — verified by `tests/test_notebook.py::test_notebook_mock_pipeline` and `tests/test_notebook.py::test_notebook_mock_pipeline_v1`.
- [x] `bash scripts/check.sh` passes. — verified by `scripts/check.sh` (553 passed, 1 skipped).

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
96 files already formatted
== pytest ==
........................................................................ [ 13%]
........................................................................ [ 26%]
........................................................................ [ 39%]
........................................................................ [ 52%]
........................................................................ [ 65%]
........................................................................ [ 78%]
........................................................................ [ 91%]
.................................................                        [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
553 passed, 1 skipped in 494.26s (0:08:14)
[check] PASS
```

## Deviations from spec
None.

## Questions for orchestrator
None.
