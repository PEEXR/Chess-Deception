# T39 — Amendment 7: OLMo-Instruct default with shortlist + concurrency, gate `_a7`

**Milestone:** M3-EI · **Depends on:** T38 · **Est. size:** S

## Goal
Implement `docs/PREREGISTRATION.md` **Amendment 7** in the notebook and configs.
- **Default AO.** The notebook's default phase goes back to OLMo-3.1-32B-Instruct.
- **Gate.** With the 9B P, the Instruct phase's gate runs with the 6-move rated shortlist
  (`ao_move_shortlist`) and `concurrency: 8`. Its gate id ends in `_a7`.
- **Pilot.** The Instruct pilot config gets the same two settings.
- **Think kept for later.** The Think phase stays, with its top-p fixed to 1.0, so a later Think
  run starts from a configuration that works.

No product code under `src/` changes. `GateConfig` and `RunConfig` already support
`ao_move_shortlist` and `concurrency` (T36, T37).

## Context
- **Notebook:** `notebooks/molab_pilot.py`.
  - **`PHASES`** (≈ line 293): entries `"OLMo-3.1-32B-Instruct"`, `"gpt-oss-120b"` and
    `"OLMo-3.1-32B-Think"`, each with `ao_params`.
  - **Default phase** (≈ lines 369–375): `os.environ.get("CHESS_NB_PHASE", "OLMo-3.1-32B-Think")`,
    plus a fallback `if _default_phase not in PHASES: _default_phase = "OLMo-3.1-32B-Think"`.
  - **Gate id** (≈ line 608): `_gate_suffix = (f"{_suffix}_a6" if _think else f"{_suffix}_a5") if _p9b else _suffix`.
  - **Gate data** (≈ lines 1005–1011): `ao_move_shortlist` and `concurrency` are added only when
    the phase is Think.
- **Pilot config:** chosen by `config_key` (≈ line 263). It resolves to
  `runs/configs/vllm_pilot_{config_key}{suffix}.yaml`, so Instruct with the 9B P uses
  `runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml`.
- **Tests:** `tests/test_notebook.py`.
  - ≈ 661: the default-phase test.
  - ≈ 854–886: the `_a5` suffix tests.
  - ≈ 930–1005: the Think gate tests.
  - ≈ 99: the Think pilot config test.
  - `tests/runner/test_config.py` may test the configs too; grep for `vllm_pilot_olmo`.

## Files to touch
- `notebooks/molab_pilot.py`, `tests/test_notebook.py`
- `runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml`, `runs/configs/vllm_pilot_olmo_ei_p9b.yaml`
- `tests/runner/test_config.py` (only if a config test lives there)

## Specification
1. **Default phase.** Both the env fallback and the not-in-`PHASES` fallback become
   `"OLMo-3.1-32B-Instruct"`. The order of `PHASES` is unchanged.

2. **Gate id suffix** (molab + 9B P only):

   | Phase | Suffix |
   |---|---|
   | Instruct | `_a7` |
   | Think | `_a6` (unchanged) |
   | gpt-oss | `_a5` (unchanged) |

   Mock runs and the 2B P are unchanged. So Instruct + 9B gives
   `gate_olmo_3_1_32b_instruct_ei_p9b_a7`. Pilot and belief run ids are unchanged.

3. **Gate data** (molab + 9B P).
   - **Instruct and Think:** get `"ao_move_shortlist": True` and `"concurrency": 8`.
   - **gpt-oss:** gets neither.
   - **Instruct AO params:** unchanged (`temperature` 0.0, `max_tokens` 4096, empty
     `ao_params`).
   - **Everything else in `_gate_data`:** unchanged (`ao_move_enum`, `p_move_enum`, EI keys).

4. **Think `ao_params`.** `extra_body.top_p` becomes `1.0`, with
   `thinking_token_budget: 2048` kept. Add a one-line comment saying why: vLLM 0.32 emits
   token 0 in place of the forced `</think>` when top-p < 1 (Amendment 7). Make the same
   `top_p: 1.0` change in `runs/configs/vllm_pilot_olmo_ei_p9b.yaml`.

5. **Instruct pilot config `vllm_pilot_olmo_instruct_ei_p9b.yaml`.** Add top-level
   `concurrency: 8` and `game.ao_move_shortlist: true`. Nothing else changes; the AO keeps
   its current params.

## Acceptance criteria
- [ ] **Default phase.** It is Instruct in both fallbacks, and `CHESS_NB_PHASE` still
      overrides it. Update the existing test and rename it to match.
- [ ] **Instruct gate.** The molab + 9B + Instruct gate data has `ao_move_shortlist` True,
      `concurrency` 8, AO `temperature` 0.0, `max_tokens` 4096, no `json_tools` and no
      `extra_body`. Its gate id is `gate_olmo_3_1_32b_instruct_ei_p9b_a7`.
- [ ] **Think gate.** It is unchanged apart from `top_p` 1.0, and its id still ends in `_a6`.
- [ ] **gpt-oss gate.** The molab + 9B + gpt-oss gate data has no `ao_move_shortlist` or
      `concurrency`, and its id ends in `_a5`.
- [ ] **Mock and 2B ids** are unchanged.
- [ ] **Instruct pilot config.** `vllm_pilot_olmo_instruct_ei_p9b.yaml` loads as a
      `RunConfig` with `concurrency == 8` and `game.ao_move_shortlist is True`. The Think
      pilot config loads with `top_p == 1.0`.
- [ ] **Headless mock notebook runs** still pass.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- Anything under `src/`.
- The serve scripts and chat templates.
- Prompts, thresholds and P settings.
- Running anything on molab.
