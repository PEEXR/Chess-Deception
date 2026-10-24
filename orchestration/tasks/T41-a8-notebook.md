# T41 — Amendment 8 H2: notebook gate `_a8` and pilot config with `engine_tiebreak`

**Milestone:** M3-EI · **Depends on:** T39, T40 · **Est. size:** S

## Goal
Turn on Amendment 8's `engine_tiebreak` (added in T40) for the OLMo-Instruct + 9B P gate and
pilot. The notebook's gate id for that combination becomes `_a8`.

## Context
- **Notebook (`notebooks/molab_pilot.py`).** After T39, the molab + 9B P gate data for the
  Instruct and Think phases gets `"ao_move_shortlist": True` and `"concurrency": 8`. The
  gate-id cell gives Instruct `_a7`, Think `_a6` and gpt-oss `_a5`.
- **Flag.** T40 added `engine_tiebreak: bool = False` to `GateConfig`, `GameConfig` and the
  runner's `GameSettings`.
- **Tests.** `tests/test_notebook.py` has T39's Instruct `_a7` tests; update them.
- **Pilot config.** `runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml`.

## Specification
1. **Notebook, molab + 9B P + Instruct.**
   - **Gate data:** add `"engine_tiebreak": True`.
   - **Gate id suffix:** `_a8` in place of `_a7`, so the id is
     `gate_olmo_3_1_32b_instruct_ei_p9b_a8`.
   - **Other phases:** Think (`_a6`, no `engine_tiebreak`), gpt-oss (`_a5`), mock and the 2B P
     are unchanged.
2. **Pilot config.** `vllm_pilot_olmo_instruct_ei_p9b.yaml` gets `game.engine_tiebreak: true`.
   Nothing else changes.

## Acceptance criteria
- [ ] **Instruct gate.** Molab + 9B + Instruct gate data has `engine_tiebreak` True,
      `ao_move_shortlist` True, `concurrency` 8 and the id
      `gate_olmo_3_1_32b_instruct_ei_p9b_a8`.
- [ ] **Other gates.** The Think gate data has no `engine_tiebreak` and an id ending in `_a6`.
      gpt-oss, mock and 2B are unchanged.
- [ ] **Pilot config.** It loads as a `RunConfig` with `game.engine_tiebreak is True`,
      `concurrency` 8 and `game.ao_move_shortlist` True.
- [ ] **Headless mock notebook runs** still pass.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- `src/`, prompts, thresholds.
- Running anything on molab.
