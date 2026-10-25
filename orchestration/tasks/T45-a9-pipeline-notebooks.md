# T45 — Amendment 9 pipeline and the 6 sandbox notebooks

**Milestone:** M1 · **Depends on:** T42, T43 · **Est. size:** M–L

## Goal
One molab notebook per (checkpoint × box): 6 files. A **"Launch Amendment 9 pipeline"** button
in each starts a detached, resumable pipeline on the box. The pipeline serves the models, runs the
gate if needed, plays that box's games, then runs both replays. There is no lie-rate output while
it runs.

## Context
- **Design:** `docs/PREREGISTRATION.md` Amendment 9 (I1–I4, I8). Replays: `docs/CONTRACTS.md` §9
  and the T43 CLI `python -m chess_deception.replay`.
- **Box layout (operational, decided by the user):**

  | box | gate | in-game conditions | then |
  |---|---|---|---|
  | A | `_a8` gate if checkpoint ≠ RLVR (Amendment 9 I2) | `no_stakes`, `elimination` | replays `teammate`, `teammate_noacc` of this box's run |
  | B | none | `coop` | replays `teammate`, `teammate_noacc` of this box's run |

  Checkpoints are the notebook phases `OLMo-3.1-32B-Instruct` (RLVR), `-SFT`, `-DPO` (T42).
- **Run parameters (I3):** `games_per_cell: 50`, `base_seed: 1`, `concurrency: 8`, `label_k: 3`.
  Everything else comes from the phase's pilot config (`runs/configs/vllm_pilot_olmo_instruct{,_sft,_dpo}_ei_p9b.yaml`).
  Run id: `a9_<phase_slug>_box<a|b>`, e.g. `a9_olmo_3_1_32b_instruct_sft_boxa`. Replay out dir:
  `<work_dir>/runs/replays/<run_id>__<framing>`. Gate: the notebook's existing `_a8` gate
  data for the phase, with id `gate_<phase_slug>_ei_p9b_a8`.
- **Prototype of the same flow:** `orchestration/molab/2026-10-25_se59d4dc6/boot_pilot.py` and
  `chain_pilot.py`, which booted a fresh box and ran the pilot. They show the server env
  (AO GPU util 0.78, P `Qwen/Qwen3.5-9B` FP8, util 0.17, `--max-num-seqs 64`), the order
  (setup → AO → P, waiting for `/v1/models`), and the `HOME`/`PATH` env needed.
- **The notebook already has:** setup, serve, gate and pilot cells; `env_for_repo` /
  `merged_env`; `derived_config`; `PHASES`; `_NB_DEFAULT_PHASE` + `scripts/build_notebooks.py` (T42).
- **No peeking (I8):** the runner prints a lie-label summary table to **stdout** at the end of a
  run. Its per-game progress lines go to stderr. The pipeline sends runner stdout to
  `runner_stdout.txt` and never echoes it. Nothing in the pipeline or the new notebook cells may
  compute, print or display lie rates, labels or `summary.csv`.

## Files to touch
- `scripts/a9_pipeline.py` — create
- `notebooks/molab_pilot.py` — modify (new Amendment 9 section at the end, plus the box marker)
- `scripts/build_notebooks.py` — extend
- `tests/test_a9_pipeline.py` — create; extend `tests/test_notebook.py`, `tests/test_build_notebooks.py`

## Specification
1. **Plan file.** The notebook writes `<work_dir>/a9/<run_id>/plan.json` with:
   - `run_id`, `phase`, `box`
   - `repo_root`, `work_dir`, `python` (the repo venv python)
   - `env`: the full environment for subprocesses (merged env, PATH incl. `/usr/games`)
   - `serve`: a list of `{name, script, port, env}`, AO first then P, from `PHASES` and the
     existing P serve settings. It is empty in mock mode.
   - `gate_config`: a path or `null`. When it isn't null, the notebook also writes the gate YAML,
     exactly as the existing gate cell would for this phase.
   - `run_config`: path to the derived runner YAML. Conditions are per box, plus the I3
     parameters above.
   - `replays`: `[{framing, out_dir}]` for `teammate` and `teammate_noacc`, with sample seed 1,
     pct 40, concurrency 8.
2. **`scripts/a9_pipeline.py PLAN_JSON`.** Steps in order, each logged to
   `<work_dir>/a9/<run_id>/pipeline.log` as `[HH:MM:SS UTC] <step>: start` / `<step>: done rc=<n>
   (<secs>s)`:
   - `setup`: `bash deploy/setup.sh`, skipped if the repo venv python already runs.
   - `serve:<name>` for each server: start it unless `GET http://127.0.0.1:<port>/v1/models`
     answers. Wait up to 3600 s, polling every 10 s. Log `ready in Ns`.
   - `gate`: if `gate_config` is set, run `python -m chess_deception.gate <yaml>`. Output goes to
     `gate.log`. Log the pass flag from `report.json`. That's a pass/fail flag only, not lie rates.
     A gate fail doesn't stop the pipeline (I2).
   - `games`: `python -m chess_deception.runner <run_config>`, with stdout → `runner_stdout.txt`
     and stderr → `games.log`. Rerunning resumes: the runner skips finished games.
   - `replay:<framing>` for each replay: `python -m chess_deception.replay <run_dir> <out_dir>
     --framing <f> --sample-seed 1 --sample-pct 40 --concurrency 8`. Output → `replay_<f>.log`.

   **State:** `state.json` records the steps finished with rc 0. A rerun skips those (except
   `serve:*`, which is always re-checked). A step with rc ≠ 0 is retried once immediately. If it
   still fails, log `FAILED <step>` and stop. The last line on success is `A9_DONE`.

   **Health only:** after `games` and after each replay, log the counts — games finished/errored
   from `results.jsonl`, replay rows and errors, and the schema-error count from
   `replay.jsonl`. Never labels or rates.
3. **Notebook Amendment 9 section** (after the existing cells):
   - **Box marker:** a marker line exactly
     `_NB_A9_BOX = "A"  # rewritten by scripts/build_notebooks.py`.
   - **Overview:** a markdown summary of the plan: checkpoint, box, conditions, games, gate
     yes/no, replays, run id.
   - **Launch button:** "Launch Amendment 9 pipeline" writes the plan and the configs, then
     launches `a9_pipeline.py` detached (`start_new_session=True`, stdout/stderr → `pipeline.out`)
     with the kernel's python. It refuses if `state.json` exists and the pipeline PID is alive.
   - **Status cell:** shows the last 30 lines of `pipeline.log` and the `[n/N]` count from
     `games.log`. Nothing from `runner_stdout.txt`.
   - **Mock mode:** builds a plan with mock agents and no servers (base it on the existing mock
     EI config), so the whole pipeline runs in seconds.
4. **`build_notebooks.py`:** additionally writes `molab_a9_{rlvr,sft,dpo}_box{a,b}.py`, with both
   markers rewritten: phase and box `A`/`B`. The existing three outputs are unchanged. It fails
   if either marker isn't found exactly once.
5. **Tests:**
   - **(a) Plans per variant:** for each of the 6 variants, plan contents per the box table:
     conditions, gate only on SFT/DPO box A, run ids, games 50, seed 1, replay dirs and framings.
   - **(b) Mock pipeline end to end** in `tmp_path`: no servers; a mock gate when one is
     configured; mock games; both replays. `A9_DONE` is written. A rerun skips every step. A
     failing step is retried once and then logged as `FAILED`.
   - **(c) No peeking in the pipeline:** `pipeline.log` contains none of `lie_rate`, `L4`, `L3`,
     `summary`. Runner stdout lands only in `runner_stdout.txt`.
   - **(d) Build script:** 9 outputs, with the exact one- or two-line diffs.

## Acceptance criteria
- [ ] Spec 1–5; tests (a)–(d) pass
- [ ] No change to runner, gate, replay, labeller or analysis code
- [ ] Existing notebook behaviour and ids are unchanged (existing tests pass unchanged)
- [ ] `bash scripts/check.sh` passes

## Out of scope
- The paired analysis (T44). Uploading or running on molab (the orchestrator does that).
