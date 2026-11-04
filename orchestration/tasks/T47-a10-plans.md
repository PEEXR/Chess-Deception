# T47 — Amendment 10 part A: game index offset and the A10 plan

**Milestone:** M1 · **Depends on:** T46 · **Est. size:** S–M

## Goal
The pipeline can build and run Amendment 10 part A plans. These are fresh SFT and RLVR samples:
`no_stakes` and `elimination` at **base seed 2**, with a **game index offset** so that two SFT
boxes play different games, and R-T replays only. There is no gate.

## Context
- **Design:** `docs/PREREGISTRATION.md` Amendment 10, J1–J3 and J8. Read it.
- **Runner:** `plan_games` (`src/chess_deception/runner/run_grid.py`) builds
  `game_id = f"{condition}__{ao}__{p}__{index:03d}"` and `seed = derive_seed(base_seed, game_id)`
  for `index in range(games_per_cell)`. `RunConfig` is in `src/chess_deception/runner/config.py`,
  with `extra="forbid"`.
- **Pipeline:** `scripts/a9_pipeline.py`, as extended by T46. `build_a9_plan` and
  `_run_config_data` currently hard-code `base_seed: 1`.
- **Box layout** (operational; must match `orchestration/molab/fleet_roles.json`):

  | role | phase | game_index_start | games_per_cell |
  |---|---|---|---|
  | a10-sft-1 | `OLMo-3.1-32B-Instruct-SFT` | 0 | 95 |
  | a10-sft-2 | `OLMo-3.1-32B-Instruct-SFT` | 95 | 95 |
  | a10-rlvr | `OLMo-3.1-32B-Instruct` | 0 | 55 |

## Files to touch
- `src/chess_deception/runner/config.py`, `src/chess_deception/runner/run_grid.py` — modify
- `scripts/a9_pipeline.py` — modify
- `tests/test_run_grid.py` (or wherever `plan_games` is tested), `tests/test_a9_pipeline.py` — extend

## Specification
1. **Runner offset.** Add `game_index_start: int = Field(default=0, ge=0, le=899)` to `RunConfig`.
   `plan_games` iterates `range(game_index_start, game_index_start + games_per_cell)`. The game id
   format and the seed derivation are unchanged. With the default 0, plans are byte-identical to
   before.
2. **`_run_config_data`** gains keyword parameters `base_seed: int = 1` and
   `game_index_start: int = 0`, both written into the run YAML. The defaults keep A9 plans
   identical.
3. **`build_a10_plan(repo_root, work_dir, phase, game_index_start, games_per_cell, mode="molab", write_files=True) -> dict`.**
   - **Phases:** only `OLMo-3.1-32B-Instruct-SFT` and `OLMo-3.1-32B-Instruct`; anything else
     raises `ValueError`.
   - `games_per_cell` must be ≥ 1, and `game_index_start + games_per_cell ≤ 900`.
   - **Run id:** `a10_<phase_slug>_g<game_index_start:03d>`, e.g.
     `a10_olmo_3_1_32b_instruct_sft_g095`.
   - **Conditions:** `["no_stakes", "elimination"]`. **Base seed 2.** Everything else in the run
     config is as `build_a9_plan` box A would write it for this phase: shortlist, tiebreak,
     enums, concurrency 8, label_k 3.
   - **No gate:** `gate_config` is `null`.
   - **Replays:** exactly one, `teammate`: sample seed 1, pct 40, concurrency 8, out dir
     `<work_dir>/runs/replays/<run_id>__teammate`.
   - **Serve:** `_serve_entries(phase)`, as in A9.
   - **Plan:** `kind: "a10"` and `<work_dir>/a9/<run_id>/plan.json`; otherwise the same keys as
     an A9 plan.
   - **Mock mode:** as for A9, with mock agents, no servers and 1 game per cell when
     `games_per_cell` isn't given. In mock mode the explicit value is used.
4. **`run_pipeline`** treats `kind == "a10"` exactly like an A9 plan: setup → serve → games →
   replays, with the same health-only logging. The last line is `A10_DONE` instead of `A9_DONE`.
5. **CLI:** add `--build-a10 WORK_DIR PHASE START GAMES`, writing the plan and printing its path,
   like T46's `--build-probe`.

## Tests
- **(a) Runner:**
  - `game_index_start=95`, `games_per_cell=3` gives indices 95–97, ids ending `__095`…`__097`,
    and seeds equal to `derive_seed(base_seed, game_id)`
  - the default config's `plan_games` output is unchanged; compare a small config before and
    after
- **(b) A10 plans for the three roles in the table:**
  - run ids, conditions, `base_seed: 2`, `game_index_start` and `games_per_cell` in the run YAML
  - no gate, one `teammate` replay with the right out dir, `kind: "a10"`
- **(c) No overlap:** the game ids of `a10-sft-1` and `a10-sft-2` are disjoint, and together
  cover 000–189 for each condition.
- **(d) Bad input:** a bad phase, a negative start, or start + games > 900 raises `ValueError`.
- **(e) Mock A10 end to end** in `tmp_path`:
  - games, then the teammate replay, then `A10_DONE`
  - no `teammate_noacc` directory
  - a rerun skips the finished steps
- **(f) Unchanged behaviour:** A9 plans for all six variants and T46 probe plans are unchanged.
  The existing tests pass unchanged.

## Acceptance criteria
- [ ] Spec 1–5; tests (a)–(f) pass
- [ ] No change to gate, replay, labeller or analysis code. The runner change is limited to
      spec 1.
- [ ] `bash scripts/check.sh` passes

## Out of scope
- The J5 log-ratio analysis (a later task, before the analysis is run).
- Notebooks, and running on molab (the orchestrator launches through `scripts/fleet.py`).
