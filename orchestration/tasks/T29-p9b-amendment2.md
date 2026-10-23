# T29 — Amendment 2: Qwen3.5-9B FP8 protégé at temperature 0.7

**Milestone:** M3-EI · **Depends on:** T28 · **Est. size:** S/M

## Goal
Make `docs/PREREGISTRATION.md` **Amendment 2** runnable from the scripts and the notebook:
P = `Qwen/Qwen3.5-9B` served with FP8, GPU memory shares AO 0.78 / P 0.17, P temperature
0.7 with thinking disabled, 10 games per cell. The current defaults (2B P) must still work
unchanged.

## Context
- `deploy/serve_p_qwen.sh` hard-codes `SERVED_NAME="qwen3.5-2b"`, `GPU_UTIL=0.15` and
  `MAX_MODEL_LEN=32768`; `MODEL` is already `${P_QWEN_MODEL:-Qwen/Qwen3.5-2B}`.
- `deploy/serve_ao_gptoss.sh` hard-codes `GPU_UTIL=0.80`.
- `openai_chat` agent params already accept `temperature` and `extra_body`
  (`agents/llm.py`, `runner/registry.py`).
- Notebook: `notebooks/molab_pilot.py` (T28 version): the settings, the serve cell
  (section 2), the gate `_gate_data["p"]`, and the `base_config` selection.

## Files to touch
- `deploy/serve_p_qwen.sh`, `deploy/serve_ao_gptoss.sh`, `deploy/RUNBOOK.md`
- `runs/configs/vllm_pilot_gptoss_ei_p9b.yaml` — create
- `notebooks/molab_pilot.py`
- `tests/test_notebook.py` and/or `tests/runner/test_config.py` (and the existing
  serve-script text tests)

## Specification
1. **`serve_p_qwen.sh`:** add env overrides with today's values as defaults:
   - `SERVED_NAME="${P_QWEN_SERVED_NAME:-qwen3.5-2b}"`
   - `GPU_UTIL="${P_QWEN_GPU_UTIL:-0.15}"`
   - `MAX_MODEL_LEN="${P_QWEN_MAX_MODEL_LEN:-32768}"`
   - `QUANTIZATION="${P_QWEN_QUANTIZATION:-}"`; when non-empty, pass
     `--quantization "$QUANTIZATION"`.
   - `P_QWEN_EXTRA_ARGS`: a whitespace-separated string, appended to the vllm args
     (`read -r -a` into an array; empty means nothing).
   Update the VRAM comment block to mention the 9B FP8 option (AO 0.78 + P 0.17).
2. **`serve_ao_gptoss.sh`:** `GPU_UTIL="${AO_GPTOSS_GPU_UTIL:-0.80}"`.
3. **`runs/configs/vllm_pilot_gptoss_ei_p9b.yaml`:** a copy of `vllm_pilot_gptoss_ei.yaml`
   with:
   - `run_id: vllm_pilot_gptoss_ei_p9b` and `games_per_cell: 10`;
   - P = `{name: qwen3.5-9b, type: openai_chat, params: {model: qwen3.5-9b, base_url:
     http://localhost:8002/v1, max_tokens: 2048, temperature: 0.7, extra_body:
     {chat_template_kwargs: {enable_thinking: false}}}}`.
   Everything else is identical.
4. **Notebook.**
   - Add `p_model_ui = mo.ui.dropdown(["qwen3.5-9b-fp8", "qwen3.5-2b"], value="qwen3.5-9b-fp8",
     label="P model")` with `settings["p_model"]`. The env `CHESS_NB_P_MODEL` may override
     the default.
   - **Serve cell:** when P is `qwen3.5-9b-fp8`, run the scripts with extra env
     `AO_GPTOSS_GPU_UTIL=0.78`, `P_QWEN_MODEL=Qwen/Qwen3.5-9B`,
     `P_QWEN_SERVED_NAME=qwen3.5-9b`, `P_QWEN_GPU_UTIL=0.17` and
     `P_QWEN_QUANTIZATION=fp8`. Use `env_for_repo(..., extra=...)`. The 2B choice is
     unchanged.
   - **Base config:** EI + gpt-oss + 9B → `vllm_pilot_gptoss_ei_p9b.yaml`. Run/gate IDs get
     an extra `_p9b` suffix (e.g. `nb_pilot_gpt_oss_120b_ei_p9b`, `gate_gpt_oss_120b_ei_p9b`).
   - **Gate:** `_gate_data["p"]` uses the same P spec as the pilot config (name, model,
     temperature 0.7, extra_body).
   - **Games-per-cell default:** 10 when P is 9B (molab mode), else as today.
   - The smoke test uses the selected base config, so it picks up the 9B P.
   - Mock mode is unaffected by the P choice.
5. No changes under `src/`.

## Acceptance criteria
- [ ] `bash -n` passes for both scripts. Text tests: the P script contains the five
      overrides and the `--quantization` passthrough; the AO script contains
      `AO_GPTOSS_GPU_UTIL`; the defaults are unchanged.
- [ ] The new config loads with `load_config`: P temperature 0.7, `extra_body` present,
      `games_per_cell == 10`, EI on, `belief: none`.
- [ ] A notebook test (AST/text-level is fine): the serve cell passes the five 9B env
      vars when the 9B is selected, and the gate's P spec equals the pilot config's P
      spec.
- [ ] Existing headless mock notebook runs (EI and v1) still pass.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- `src/` changes, the OLMo configs.
