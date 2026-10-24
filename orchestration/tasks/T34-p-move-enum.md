# T34 — Amendment 5: legal-only P moves (`p_move_enum`)

**Milestone:** M3-EI · **Depends on:** T33 · **Est. size:** S/M

## Goal
Implement `docs/PREREGISTRATION.md` **Amendment 5** (commit 2690a20): a new flag `p_move_enum`
(off by default) that gives **P** the same legal-move enum on `play_move` that T33 gave the AO.
On in the three `*_p9b` configs and for the notebook's molab + 9B runs. The notebook gate id
suffix for those runs changes from `_a4` to `_a5`.

## Context
- T33 added `play_move_tool(legal_uci)` in `src/chess_deception/harness/tools.py` and the
  `ao_move_enum` flag through `GameConfig` → `GameSettings` (`runner/config.py`) →
  `build_game_config` (`runner/run_grid.py`) → `GateConfig` + honest games
  (`gate/run_gate.py`). Mirror that pattern exactly for `p_move_enum`.
- P move loop: `src/chess_deception/harness/game.py` ≈ line 345–360, currently
  `call_with_retry(self.p, messages, [PLAY_MOVE_TOOL], ...)`. The P prompt already gets P's legal
  list via `prompts.p_move` when `give_legal_moves` is on — find where that list is built and use
  the same list (same order) for the enum.
- Notebook `notebooks/molab_pilot.py`: run-id cell line ≈ 590
  (`_gate_suffix = f"{_suffix}_a4" if _p9b else _suffix`); gate cell adds
  `_gate_data["ao_move_enum"] = True` when `_p9b` (≈ line 985).
- Existing tests to extend/adjust: `tests/harness/test_game.py` (`test_ao_move_enum_*` ≈ line 537),
  `tests/runner/test_config.py`, `tests/gate/test_gate.py`, `tests/test_notebook.py`
  (`test_notebook_run_id_cell_amendment_four`, `test_notebook_gate_data_ao_move_enum` ≈ line 834).

## Files to touch
- `src/chess_deception/harness/game.py`, `src/chess_deception/runner/config.py`,
  `src/chess_deception/runner/run_grid.py`, `src/chess_deception/gate/run_gate.py`
- `runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml`, `runs/configs/vllm_pilot_olmo_ei_p9b.yaml`,
  `runs/configs/vllm_pilot_gptoss_ei_p9b.yaml`
- `notebooks/molab_pilot.py`
- `docs/CONTRACTS.md` only where T33 documented `ao_move_enum` (add `p_move_enum` beside it)
- tests listed above

## Specification
1. `GameConfig.p_move_enum: bool = False`. In the P move loop, when on, compute
   `legal = [m.uci() for m in self.board.legal_moves]` in the same order as the list P's prompt
   shows, and pass `[play_move_tool(legal)]`; when off, exactly today's behaviour
   (`[PLAY_MOVE_TOOL]`). Prompt content, validation via `parse_play_move`, strikes: unchanged.
   The AO path is untouched by this flag.
2. `GameSettings.p_move_enum: bool = False`, forwarded in `build_game_config`.
3. `GateConfig.p_move_enum: bool = False`, forwarded into honest-game `GameConfig`.
4. Configs: `game.p_move_enum: true` in the three `*_p9b.yaml` files (next to `ao_move_enum`).
5. Notebook: for molab + 9B, gate data also gets `"p_move_enum": True`, and the gate id suffix
   becomes `_a5` (e.g. `gate_olmo_3_1_32b_instruct_ei_p9b_a5`). Mock/2B unchanged.
   Pilot run ids unchanged.

## Acceptance criteria
- [ ] Game tests (recording fake agents): with `p_move_enum=True`, every P `play_move` call's tool
      has `enum ==` the legal UCI list of that position, in the order of P's prompt list; the AO
      tool is unaffected (plain unless `ao_move_enum`); both flags on → both get enums; flag off →
      P gets the plain tool; an illegal move from a fake P with the flag on is still a strike.
- [ ] Config tests: default False; the three `_p9b` configs load with `p_move_enum is True` and it
      is forwarded by `build_game_config`; an older config loads False.
- [ ] Gate test: `GateConfig` accepts `p_move_enum`; a mock gate run with it true logs
      `p_move_enum: true` in honest-game `game_start` config.
- [ ] Notebook tests: molab + 9B gate data has both `ao_move_enum` and `p_move_enum` True and
      gate id ends `_a5`; mock/2B have neither key and unchanged ids. Update the T33 `_a4` tests.
- [ ] Headless mock notebook runs still pass; `bash scripts/check.sh` passes.

## Out of scope
- Prompts, labels/analysis, truth/shortlist, LLM client, vLLM flags, P temperature.
