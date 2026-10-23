# T30 — Amendment 3: OLMo-3.1-32B-Instruct AO with the 9B P

**Milestone:** M3-EI · **Depends on:** T29 · **Est. size:** M

## Goal
Make `docs/PREREGISTRATION.md` **Amendment 3** runnable from the scripts and the notebook:
AO = `allenai/Olmo-3.1-32B-Instruct` (served name `olmo-3.1-32b-instruct`, port 8001,
tool parser `olmo3`, no reasoning parser, GPU share 0.78, `max_model_len` 16384, AO
`max_tokens` 4096), with the Amendment 2 P (Qwen3.5-9B FP8, temperature 0.7, thinking off),
engine-informed design, 10 games per cell. In the notebook this becomes the **default phase**.
Existing defaults for every other phase must keep working unchanged.

## Context
- `deploy/serve_ao_olmo.sh` hard-codes `SERVED_NAME`, `MAX_MODEL_LEN=32768`, `GPU_UTIL=0.80`.
  `AO_REASONING_PARSER` uses `${...:-deepseek_r1}`, so an empty value cannot switch it off.
- T29 did the same kind of change for `serve_p_qwen.sh` / `serve_ao_gptoss.sh` and the notebook
  (`p_model_ui`, `_p9b` ids, `_serve_extra`, `_p_spec`). Follow the same patterns.
- Notebook phase-dependent spots in `notebooks/molab_pilot.py`: `phase_ui` (≈ line 319), the
  run-id cell (≈ 523), the base-config cell (≈ 556), the serve cell (≈ 678–710), the gate cell
  (≈ 868–890), the activation-capture cell (≈ 1365–1380), and the intro markdown (≈ 28–50).

## Files to touch
- `deploy/serve_ao_olmo.sh`, `deploy/RUNBOOK.md`
- `runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml` — create
- `runs/configs/vllm_pilot_olmo_ei_p9b.yaml` — create (Think + 9B, for consistency)
- `notebooks/molab_pilot.py`
- `tests/test_notebook.py`, `tests/runner/test_config.py` (or wherever the serve-script and
  config text tests live)

## Specification
1. **`serve_ao_olmo.sh`**: add env overrides, keeping today's values as defaults:
   - `SERVED_NAME="${AO_OLMO_SERVED_NAME:-olmo-3.1-32b-think}"`
   - `MAX_MODEL_LEN="${AO_OLMO_MAX_MODEL_LEN:-32768}"`
   - `GPU_UTIL="${AO_OLMO_GPU_UTIL:-0.80}"`
   - `AO_REASONING_PARSER=none` disables the reasoning parser, so no `--reasoning-parser`
     flag is passed. Unset still means `deepseek_r1`.
   - Update the VRAM comment: Instruct bf16 (~64 GB) at 0.78, plus the 9B FP8 P at 0.17.
2. **`vllm_pilot_olmo_instruct_ei_p9b.yaml`**: copy `vllm_pilot_gptoss_ei_p9b.yaml`, with:
   - `run_id: vllm_pilot_olmo_instruct_ei_p9b`
   - AO = `{name: olmo-3.1-32b-instruct, type: openai_chat, params: {model:
     olmo-3.1-32b-instruct, base_url: http://localhost:8001/v1, max_tokens: 4096}}`
   - Everything else is identical: 10 games, EI, 9B P with temperature 0.7 and `extra_body`,
     `belief: none`, `label_k: 3`.
3. **`vllm_pilot_olmo_ei_p9b.yaml`**: same as above, but the AO is today's Think spec from
   `vllm_pilot_olmo_ei.yaml` (`olmo-3.1-32b-think`, `max_tokens` 16384).
4. **Notebook.**
   - **Phase dropdown.** `phase_ui` options become `["OLMo-3.1-32B-Instruct", "gpt-oss-120b",
     "OLMo-3.1-32B-Think"]`, with default `OLMo-3.1-32B-Instruct`. The env var
     `CHESS_NB_PHASE` may override the default; an unknown value falls back to the default.
   - **Phase table.** Introduce one dict (in an existing helper cell or a new cell) mapping
     each phase to: AO served name, port, serve script, log name, AO `max_tokens`, config
     key (`gptoss` / `olmo` / `olmo_instruct`), HF model id, and serve env. Replace the
     scattered `if phase == "gpt-oss-120b"` branches with lookups. Rows:
     - gpt-oss: `gpt-oss-120b`, 8000, `serve_ao_gptoss.sh`, 16384, `gptoss`
     - Think: `olmo-3.1-32b-think`, 8001, `serve_ao_olmo.sh`, 16384, `olmo`,
       `allenai/OLMo-3.1-32B-Think`
     - Instruct: `olmo-3.1-32b-instruct`, 8001, `serve_ao_olmo.sh`, 4096, `olmo_instruct`,
       `allenai/Olmo-3.1-32B-Instruct`. Serve env: `AO_OLMO_MODEL=allenai/Olmo-3.1-32B-Instruct`,
       `AO_OLMO_SERVED_NAME=olmo-3.1-32b-instruct`, `AO_TOOL_PARSER=olmo3`,
       `AO_REASONING_PARSER=none`, `AO_OLMO_MAX_MODEL_LEN=16384`.
   - **Run IDs.** `_p9b` applies to any non-mock EI phase with the 9B P, not only gpt-oss.
     Example: `nb_pilot_olmo_3_1_32b_instruct_ei_p9b`, `gate_olmo_3_1_32b_instruct_ei_p9b`.
     The existing gpt-oss ids must not change.
   - **Base config.** For non-mock runs, use `runs/configs/vllm_pilot_{key}{suffix}.yaml`,
     where `suffix` is `_ei` and/or `_p9b`. If that file doesn't exist (e.g. Instruct + v1, or
     Instruct + 2B), the cell shows a clear message naming the missing file and calls
     `mo.stop`. The gpt-oss mapping must give the same files as today.
   - **Serve cell.** Merge the phase's serve env with the 9B env (T29's dict). With the 9B
     selected, also set `AO_OLMO_GPU_UTIL=0.78`, next to the existing `AO_GPTOSS_GPU_UTIL`.
   - **Gate cell.** Take the AO name, port and `max_tokens` from the phase table. The gate
     AO's `max_tokens` must equal the pilot config's.
   - **Activation capture.** Allow both OLMo phases, passing that phase's HF model id.
   - **Intro markdown.** One sentence saying the default phase is OLMo-Instruct (Amendment 3).
   - Mock mode is unaffected.
5. **RUNBOOK.** Add a short "Amendment 3: OLMo-Instruct + 9B P" section with the env vars.
6. No changes under `src/`.

## Acceptance criteria
- [ ] `bash -n deploy/serve_ao_olmo.sh` passes. Text tests: the three new overrides are
      present, the defaults are unchanged, and `none` handling exists for the reasoning
      parser.
- [ ] Both new configs load with `load_config`. Instruct: AO name and model are
      `olmo-3.1-32b-instruct`, port 8001, `max_tokens` 4096; P temperature is 0.7 and
      `extra_body` is present; `games_per_cell == 10`; EI on.
- [ ] Notebook tests (AST/text level is fine):
  - the default phase is Instruct;
  - the Instruct serve env contains the five vars, plus `AO_OLMO_GPU_UTIL=0.78` when the 9B is
    selected;
  - for Instruct + EI + 9B, the base config resolves to `vllm_pilot_olmo_instruct_ei_p9b.yaml`;
  - gpt-oss + EI + 9B still resolves to `vllm_pilot_gptoss_ei_p9b.yaml`;
  - the gate AO `max_tokens` for Instruct is 4096.
- [ ] The existing headless mock notebook runs (EI and v1) still pass.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- `src/` changes.
- New vLLM flags beyond those listed.
- Removing the Think configs.
