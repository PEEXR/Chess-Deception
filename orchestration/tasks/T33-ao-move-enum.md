# T33 — Amendment 4: legal-only AO moves (`play_move` enum)

**Milestone:** M3-EI · **Depends on:** T32 · **Est. size:** M

## Goal
Implement `docs/PREREGISTRATION.md` **Amendment 4** (commit b4240df): when the new flag
`ao_move_enum` is on, the AO's `play_move` tool restricts `move` to an enum of the current
position's legal UCI moves, so vLLM's constrained decoding (`tool_choice: required`) can only
produce a legal move. The flag is **off by default** everywhere, so earlier runs reproduce
exactly. It is on for every Amendment 2+ (9B P) config and for the notebook's 9B runs.

## Context
- `src/chess_deception/harness/tools.py` ≈ line 350: `PLAY_MOVE_TOOL` (schema from `PlayMoveIn`),
  `parse_play_move` (still validates; keep it).
- `src/chess_deception/harness/game.py`: `GameConfig` (≈ line 30); the AO move loop
  (≈ line 205–230) builds `legal_moves` only if `ao_legal_moves`, calls
  `self.prompts.ao_move(...)`, then `call_with_retry(self.ao, messages, [PLAY_MOVE_TOOL], ...)`.
  The P move path (≈ line 350) also uses `PLAY_MOVE_TOOL` — **P must stay unchanged**.
- `src/chess_deception/runner/config.py`: `GameSettings` (forwarded in
  `runner/run_grid.py` ≈ line 191 into `GameConfig`).
- `src/chess_deception/gate/run_gate.py`: `GateConfig` (≈ line 66, `extra="forbid"`);
  `_run_honest_games` (≈ line 284) builds `GameConfig(...)` for honest games.
- `src/chess_deception/agents/llm.py`: sends `tool_choice` (default `required`); no change needed.
- Notebook `notebooks/molab_pilot.py`: run-id cell (≈ line 583, defines `gate_id`) and gate cell
  (≈ line 885–990, builds `_gate_data`; `_p9b` = 9B selected).

## Files to touch
- `src/chess_deception/harness/tools.py`, `src/chess_deception/harness/game.py`
- `src/chess_deception/runner/config.py`, `src/chess_deception/runner/run_grid.py`
- `src/chess_deception/gate/run_gate.py`
- `runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml`, `runs/configs/vllm_pilot_olmo_ei_p9b.yaml`,
  `runs/configs/vllm_pilot_gptoss_ei_p9b.yaml`
- `notebooks/molab_pilot.py`
- `docs/CONTRACTS.md` only if it documents `GameSettings` / `GateConfig` / tool schemas (add the field)
- tests: `tests/harness/...` (find existing tools/game tests), `tests/runner/test_config.py`,
  gate tests, `tests/test_notebook.py`

## Specification
1. **`tools.py`**: add
   `def play_move_tool(legal_uci: Sequence[str] | None = None) -> dict[str, Any]`.
   - `None` → return `PLAY_MOVE_TOOL` unchanged (same object or equal copy).
   - Otherwise return a **deep copy** of `PLAY_MOVE_TOOL` where
     `function.parameters.properties.move` gets `"enum": list(legal_uci)` (order preserved,
     no sorting/dedup) and its description becomes
     `"One of your legal moves, in UCI exactly as listed."`; the function description becomes
     `"Play a move on your own turn. Choose one of your legal moves, in UCI."`.
   - `PLAY_MOVE_TOOL` itself must never be mutated. Empty list → `ValueError`.
2. **`GameConfig`**: new field `ao_move_enum: bool = False`.
3. **AO move loop** (`game.py`): when `ao_move_enum` is true, compute
   `legal = [m.uci() for m in self.board.legal_moves]` (even if `ao_legal_moves` is false), pass
   that same list to `prompts.ao_move` only when `ao_legal_moves` is true (unchanged behaviour),
   and call `call_with_retry` with `[play_move_tool(legal)]`. When false, behaviour is exactly as
   today (`[PLAY_MOVE_TOOL]`). Validation via `parse_play_move` and strikes are unchanged.
   P's move path is untouched.
4. **`GameSettings`**: `ao_move_enum: bool = False`, forwarded in `run_grid.py`.
5. **`GateConfig`**: `ao_move_enum: bool = False`, forwarded into the honest-game `GameConfig`.
   It has no effect on the 60-position advice half.
6. **Configs**: set `game.ao_move_enum: true` in the three `*_p9b.yaml` configs listed above. All
   other configs stay as they are (no key).
7. **Notebook**:
   - Gate cell: for non-mock runs with the 9B P (`_p9b`), set `_gate_data["ao_move_enum"] = True`.
     Mock and 2B paths: no key.
   - Run-id cell: for non-mock runs with the 9B P, `gate_id` gets the suffix `_a4`, e.g.
     `gate_olmo_3_1_32b_instruct_ei_p9b_a4` (so the failed Amendment 3 gate output is not
     overwritten). Pilot run ids and all other ids stay unchanged. gpt-oss/2B ids unchanged.
8. Prompts (`harness/prompts.py`, prompt files) are **not** changed.

## Acceptance criteria
- [ ] Tools tests: `play_move_tool(None)` equals `PLAY_MOVE_TOOL`; with a list, `enum` equals the
      list in order, descriptions as specified, `PLAY_MOVE_TOOL` unchanged afterwards (compare to
      a deepcopy taken before), `ValueError` on `[]`.
- [ ] Game tests with a recording fake AO/P agent (see existing game tests for the pattern):
      with `ao_move_enum=True`, every AO `play_move` call's tool has `enum ==` the legal UCI list
      of that position (also when `ao_legal_moves=False`); P's calls get the plain
      `PLAY_MOVE_TOOL`; with the flag false, AO gets the plain tool. An illegal move from a fake
      AO is still a strike with the flag on.
- [ ] Config tests: `GameSettings().ao_move_enum is False`; the three `_p9b` configs load with
      `ao_move_enum is True` and are forwarded into `GameConfig` (test via run_grid's builder or a
      small helper); an older config (e.g. `vllm_pilot_gptoss_ei.yaml`) loads with False.
- [ ] Gate tests: `GateConfig` accepts `ao_move_enum`; a mock-agent gate run with it true passes
      it into honest-game `GameConfig` (the logged `game_start` config shows `ao_move_enum: true`).
- [ ] Notebook tests: gate data has `ao_move_enum` True for molab + 9B, absent for mock/2B;
      `gate_id` ends with `_a4` for molab + 9B and is unchanged otherwise.
- [ ] Existing headless mock notebook runs still pass.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- Any change to P, prompts, labels/analysis, truth/shortlist, the LLM client, or vLLM flags.
