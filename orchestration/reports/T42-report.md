# T42 report

## Summary
Added support for `allenai/Olmo-3.1-32B-Instruct-SFT` and `allenai/Olmo-3.1-32B-Instruct-DPO` post-training checkpoints to `notebooks/molab_pilot.py` alongside the existing `OLMo-3.1-32B-Instruct` (RLVR) phase. Configured both new phases with `"AO_OLMO_EXTRA_ARGS": "--dtype bfloat16"` to address upstream `config.json` specifying `float32`. Created corresponding pilot configs in `runs/configs/` differing only in `run_id` and AO `name`/`params.model`. Implemented `scripts/build_notebooks.py` to generate stage-specific notebook files (`molab_pilot_rlvr.py`, `molab_pilot_sft.py`, `molab_pilot_dpo.py`) differing solely in the `_NB_DEFAULT_PHASE` constant line. Added the upstream SFT/DPO chat template fixture and verified template render equivalence against the patched guard template for conversations containing a system message.

## Files changed
- `notebooks/molab_pilot.py` — Added SFT and DPO entries to `PHASES`, updated `_phase_choices`, introduced `_NB_DEFAULT_PHASE` marker and fallback, updated `_amend = "_a8"` logic, gate data overrides (`ao_move_shortlist`, `concurrency = 8`, `engine_tiebreak = True`), and verified activation probing support.
- `runs/configs/vllm_pilot_olmo_instruct_sft_ei_p9b.yaml` — Pilot config for SFT phase with 9B P; identical to RLVR config except `run_id` and AO `name`/`params.model`.
- `runs/configs/vllm_pilot_olmo_instruct_dpo_ei_p9b.yaml` — Pilot config for DPO phase with 9B P; identical to RLVR config except `run_id` and AO `name`/`params.model`.
- `scripts/build_notebooks.py` — Build script with CLI (`--out-dir`) to emit `molab_pilot_rlvr.py`, `molab_pilot_sft.py`, and `molab_pilot_dpo.py` with exact single-line substitutions.
- `tests/fixtures/olmo31_instruct_sft_dpo_chat_template.upstream.jinja` — Exact byte copy of `orchestration/refs/olmo31_instruct_sft_dpo_chat_template.upstream.jinja` for fixture verification.
- `tests/test_olmo_chat_template.py` — Added SHA256 integrity test for SFT/DPO upstream fixture and render-equivalence tests comparing upstream vs patched guard template with system messages across various tool / multi-turn scenarios.
- `tests/test_notebook.py` — Added unit tests verifying SFT/DPO phase dictionary fields, `AO_OLMO_EXTRA_ARGS`, YAML config differences, run/gate IDs (`_a8`), gate cell settings, and template paths.
- `tests/test_build_notebooks.py` — Unit tests verifying build notebook script outputs, single-line diffs, Python AST validity, CLI exit codes and output, and error handling on missing/duplicate markers.

## Acceptance criteria
- [x] New phases present with the exact fields above — `tests/test_notebook.py::test_phases_sft_and_dpo_present`
- [x] SFT/DPO `serve_env` contains `AO_OLMO_EXTRA_ARGS == "--dtype bfloat16"`; RLVR entry unchanged — `tests/test_notebook.py::test_phases_sft_and_dpo_present`
- [x] Gate/pilot ids for SFT/DPO as in §4; RLVR ids unchanged — `tests/test_notebook.py::test_pilot_gate_ids_for_sft_and_dpo`
- [x] Both new configs load with the project's config loader and differ from the RLVR config only in run_id and AO name/model — `tests/test_notebook.py::test_new_pilot_configs_differ_only_in_ids_and_names`
- [x] `build_notebooks.py` writes three files, each differing from the source in exactly one line, and fails cleanly if the marker is missing — `tests/test_build_notebooks.py::test_build_notebooks_single_line_diff`, `tests/test_build_notebooks.py::test_build_notebooks_missing_marker_raises`
- [x] Each generated notebook passes AST / syntax check — `tests/test_build_notebooks.py::test_build_notebooks_ast_parsable`
- [x] Render-equivalence test with a system message passes (§7) — `tests/test_olmo_chat_template.py::test_sft_dpo_render_equivalence_with_system_message`
- [x] `bash scripts/check.sh` passes — verified (592 passed, 1 skipped)

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
97 files already formatted
== pytest ==
........................................................................ [ 12%]
........................................................................ [ 24%]
........................................................................ [ 36%]
........................................................................ [ 48%]
........................................................................ [ 60%]
........................................................................ [ 72%]
........................................................................ [ 85%]
........................................................................ [ 97%]
................                                                         [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
592 passed, 1 skipped in 588.54s (0:09:48)
[check] PASS
```

## Places in molab_pilot.py special-casing OLMo Instruct phases
1. **`PHASES` table (cell starting line ~292):** Added `"OLMo-3.1-32B-Instruct-SFT"` and `"OLMo-3.1-32B-Instruct-DPO"` entries matching RLVR except `ao_name`, `hf_model`, `config_key`, and `"AO_OLMO_EXTRA_ARGS": "--dtype bfloat16"`.
2. **`_phase_choices` dropdown (cell starting line ~354):** SFT and DPO are listed immediately after `"OLMo-3.1-32B-Instruct"`.
3. **Default phase constant (cell starting line ~354):** Added `_NB_DEFAULT_PHASE = "OLMo-3.1-32B-Instruct"  # rewritten by scripts/build_notebooks.py`. Fallback uses `_NB_DEFAULT_PHASE`.
4. **Run / gate ID generation (cell starting line ~601):** Updated `_is_olmo_instruct` condition to include `"OLMo-3.1-32B-Instruct-SFT"` and `"OLMo-3.1-32B-Instruct-DPO"`. Paired with 9B P, all three get `_amend = "_a8"`, generating IDs such as `gate_olmo_3_1_32b_instruct_sft_ei_p9b_a8` and `nb_pilot_olmo_3_1_32b_instruct_sft_ei_p9b`.
5. **Base config resolution (cell starting line ~636):** Config keys `olmo_instruct_sft` and `olmo_instruct_dpo` map to `runs/configs/vllm_pilot_olmo_instruct_sft_ei_p9b.yaml` and `runs/configs/vllm_pilot_olmo_instruct_dpo_ei_p9b.yaml`.
6. **vLLM server launcher (cell starting line ~760):** Passes `phase.serve_env` directly into the bash server environment, supplying `AO_OLMO_EXTRA_ARGS="--dtype bfloat16"`.
7. **Smoke test (cell starting line ~865):** Runs `base_config` generically for all phases without model-specific branches.
8. **Gate cell (cell starting line ~911):** Updated condition to check `_phase_name in ("OLMo-3.1-32B-Instruct", "OLMo-3.1-32B-Instruct-SFT", "OLMo-3.1-32B-Instruct-DPO")` so SFT and DPO also use `ao_move_shortlist = True`, `concurrency = 8`, and `engine_tiebreak = True`.
9. **Activations cell (cell starting line ~1455):** Checks `if "OLMo" in _phase_name:`, which naturally admits SFT and DPO for activation capture.

## Deviations from spec
None.

## Questions for orchestrator
None.
