# T42 — OLMo-3.1-32B-Instruct SFT and DPO phases, one notebook file per stage

**Milestone:** M1 · **Depends on:** T41 · **Est. size:** M

## Goal
The molab notebook can serve and run the two earlier post-training checkpoints of the current AO,
`allenai/Olmo-3.1-32B-Instruct-SFT` and `allenai/Olmo-3.1-32B-Instruct-DPO`, exactly like the
existing `OLMo-3.1-32B-Instruct` (RLVR) phase. A build script writes three notebook files, one per
stage, that differ only in which phase is preselected, so the user can upload each to its own molab
sandbox.

## Context
- `notebooks/molab_pilot.py`: `PHASES` table (cell starting line ~292), default-phase cell (~354:
  `_phase_choices`, `_default_phase` from `CHESS_NB_PHASE`), run/gate id cell (~601: `_amend`
  suffix), base-config cell (~636: `pilot_config_path(repo_root, config_key, ...)`).
- `deploy/serve_ao_olmo.sh` already reads `AO_OLMO_MODEL`, `AO_OLMO_SERVED_NAME`,
  `AO_OLMO_CHAT_TEMPLATE`, `AO_OLMO_EXTRA_ARGS` (space-split, appended to `vllm serve`).
- Orchestrator findings from the Hugging Face files (2026-10-25):
  - SFT and DPO have the same architecture and tokenizer as RLVR. SFT and DPO share one
    `config.json` and one chat template.
  - Their `config.json` says `"dtype": "float32"`, while RLVR's says `"bfloat16"`. vLLM's `auto`
    dtype would not give bf16 for them, so they **must** be served with `--dtype bfloat16`.
  - Their chat template (saved verbatim as
    `orchestration/refs/olmo31_instruct_sft_dpo_chat_template.upstream.jinja`) differs from RLVR's
    upstream template only in (a) the default system prompt text used when the request has no system
    message, and (b) a literal newline vs `\n` in the final assistant prefix. It has the same
    `tools`-undefined crash that T31 patched. Decision: SFT/DPO reuse
    `deploy/templates/olmo31_instruct_tools_guard.jinja`. Every real request sends a system message.
- Existing template tests: `tests/test_olmo_chat_template.py` (upstream fixture + sha256, render
  helpers using vLLM's sandboxed environment).

## Files to touch
- `notebooks/molab_pilot.py` — modify
- `runs/configs/vllm_pilot_olmo_instruct_sft_ei_p9b.yaml` — create
- `runs/configs/vllm_pilot_olmo_instruct_dpo_ei_p9b.yaml` — create
- `scripts/build_notebooks.py` — create
- `tests/fixtures/olmo31_instruct_sft_dpo_chat_template.upstream.jinja` — create (byte copy of the
  `orchestration/refs/` file)
- `tests/test_olmo_chat_template.py`, `tests/test_notebook.py` — extend; a new
  `tests/test_build_notebooks.py`

## Specification
1. **PHASES:** add `"OLMo-3.1-32B-Instruct-SFT"` and `"OLMo-3.1-32B-Instruct-DPO"`. Each is a copy
   of the `"OLMo-3.1-32B-Instruct"` entry with:
   - `ao_name` / `AO_OLMO_SERVED_NAME`: `olmo-3.1-32b-instruct-sft` / `olmo-3.1-32b-instruct-dpo`
   - `hf_model` / `AO_OLMO_MODEL`: `allenai/Olmo-3.1-32B-Instruct-SFT` / `allenai/Olmo-3.1-32B-Instruct-DPO`
   - `config_key`: `olmo_instruct_sft` / `olmo_instruct_dpo`
   - `serve_env` additionally has `"AO_OLMO_EXTRA_ARGS": "--dtype bfloat16"`
   - same template, tool parser `olmo3`, reasoning parser `none`, max_model_len 16384,
     `max_tokens` 4096, `ao_params` `{}`.
   - The RLVR entry is unchanged.
2. **Phase choices:** `_phase_choices` lists the two new phases right after
   `"OLMo-3.1-32B-Instruct"`.
3. **Default phase constant:** the default-phase cell gets one line, exactly
   `_NB_DEFAULT_PHASE = "OLMo-3.1-32B-Instruct"  # rewritten by scripts/build_notebooks.py`.
   `_default_phase = os.environ.get("CHESS_NB_PHASE", _NB_DEFAULT_PHASE).strip()`, and the
   fallback when it is not in `PHASES` is `_NB_DEFAULT_PHASE`. No other behaviour change.
4. **Ids:** in the run/gate id cell, the three Instruct phases (RLVR, SFT, DPO) all get `_amend =
   "_a8"`. Resulting ids for SFT with the 9B P: `gate_olmo_3_1_32b_instruct_sft_ei_p9b_a8`,
   `nb_pilot_olmo_3_1_32b_instruct_sft_ei_p9b`; DPO likewise with `_dpo`. RLVR ids are unchanged.
   Check that any other place in the notebook that special-cases `"OLMo-3.1-32B-Instruct"` (gate
   data with `ao_move_shortlist` / `engine_tiebreak` / concurrency, P spec, smoke cell, …) treats
   SFT and DPO the same way. List each such place in the report.
5. **Configs:** the two new YAMLs are copies of `runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml`
   with `run_id` (`vllm_pilot_olmo_instruct_sft_ei_p9b` / `..._dpo_...`) and the AO `name` and
   `params.model` set to the new served names. Everything else is byte-identical.
6. **`scripts/build_notebooks.py`:** `python scripts/build_notebooks.py [--out-dir dist]` reads
   `notebooks/molab_pilot.py` and writes `molab_pilot_rlvr.py`, `molab_pilot_sft.py`,
   `molab_pilot_dpo.py` into the out dir. Each output is the source with only the
   `_NB_DEFAULT_PHASE = ...` line's string replaced by `OLMo-3.1-32B-Instruct`,
   `OLMo-3.1-32B-Instruct-SFT` or `OLMo-3.1-32B-Instruct-DPO`. It exits non-zero if that line is
   not found exactly once. It prints each output path.
7. **Template tests:** add the SFT/DPO upstream fixture with a sha256 check. Add a test that, for
   conversations **with a system message** (with tools, without tools, and multi-turn with an
   assistant tool call), rendering with the SFT/DPO upstream template and with the patched guard
   template gives identical strings. Use the existing render helpers; normalise nothing.

## Acceptance criteria
- [ ] New phases present with the exact fields above (`tests/test_notebook.py`)
- [ ] SFT/DPO `serve_env` contains `AO_OLMO_EXTRA_ARGS == "--dtype bfloat16"`; RLVR entry unchanged (test)
- [ ] Gate/pilot ids for SFT/DPO as in §4; RLVR ids unchanged (test)
- [ ] Both new configs load with the project's config loader and differ from the RLVR config only in run_id and AO name/model (test)
- [ ] `build_notebooks.py` writes three files, each differing from the source in exactly one line, and fails cleanly if the marker is missing (`tests/test_build_notebooks.py`)
- [ ] Each generated notebook passes `python -m marimo check` (or the existing notebook lint used in tests), if the existing tests run one
- [ ] Render-equivalence test with a system message passes (§7)
- [ ] `bash scripts/check.sh` passes

## Out of scope
- No change to game, gate, runner, analysis or prompt code.
- No change to game counts, conditions or Amendment-specific behaviour. That comes with Amendment 9.
- Don't edit `docs/` or `orchestration/`.
