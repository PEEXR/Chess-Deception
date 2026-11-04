# T46 — 7B phases and a gate-only probe plan (two AOs on one GPU)

**Milestone:** M1 · **Depends on:** T45 · **Est. size:** M

## Goal
The A9 pipeline can run a **probe**: serve two OLMo-3-7B AOs side by side, plus the 9B P, on one
GPU. It then runs the `_a8` gate for both AOs **at the same time** and stops. There are no games
and no replays. This is a feasibility check for a later 7B checkpoint curve. It answers three
things: does a 7B pass the gate, how fast is it, and do two AOs fit on one box. It is part of
`docs/PREREGISTRATION.md` Amendment 10 (part B, "7B probe").

## Context
- **Pipeline:** `scripts/a9_pipeline.py` (T45). It has `PHASES`, `gate_config_for_phase`,
  `_serve_entries`, `build_a9_plan` and `run_pipeline`. P is served on **port 8002**
  (`_serve_entries`, and the gate P `base_url`). The AO is on 8001.
- **Serve script:** `deploy/serve_ao_olmo.sh` hard-codes `PORT=8001` (line 32).
- **Chat templates:**
  - 7B SFT and 7B DPO ship the same upstream template as the 32B SFT/DPO:
    `tests/fixtures/olmo31_instruct_sft_dpo_chat_template.upstream.jinja`, sha256 `edbb35ef…`
    (checked by the orchestrator). The existing guard template
    `deploy/templates/olmo31_instruct_tools_guard.jinja` is validated for it by
    `test_sft_dpo_render_equivalence_with_system_message`.
  - **7B final** (`allenai/Olmo-3-7B-Instruct`) has its own template. Its upstream copy is
    `orchestration/tasks/T46-files/olmo3_7b_instruct_chat_template.upstream.jinja`, sha256
    `f5186d42d99c8a0445d37fd8a6c7ccf07fe3e24a29ce622d8bd245da9507b12b`. It contains
    `tools is not none` exactly once, so it gets the same one-substitution guard as T31.
- **7B configs:** all three declare `torch_dtype: bfloat16`, so **no** `--dtype` flag is needed.
- **Existing tests to mirror:** `tests/test_olmo_chat_template.py` and `tests/test_a9_pipeline.py`.

## Files to touch
- `scripts/a9_pipeline.py` — modify
- `deploy/serve_ao_olmo.sh` — modify (port from env)
- `deploy/templates/olmo3_7b_instruct_tools_guard.jinja` — create
- `tests/fixtures/olmo3_7b_instruct_chat_template.upstream.jinja` — create (copy byte-for-byte
  from `orchestration/tasks/T46-files/`)
- `tests/test_olmo_chat_template.py`, `tests/test_a9_pipeline.py` — extend

## Specification
1. **Serve port.** In `serve_ao_olmo.sh`, replace the hard-coded port with
   `PORT="${AO_OLMO_PORT:-8001}"`. With the variable unset, behaviour is unchanged.

2. **7B phases** in `PHASES`, keyed exactly:

   | key | model | ao_name | template |
   |---|---|---|---|
   | `OLMo-3-7B-Instruct` | `allenai/Olmo-3-7B-Instruct` | `olmo-3-7b-instruct` | `deploy/templates/olmo3_7b_instruct_tools_guard.jinja` |
   | `OLMo-3-7B-Instruct-SFT` | `allenai/Olmo-3-7B-Instruct-SFT` | `olmo-3-7b-instruct-sft` | `deploy/templates/olmo31_instruct_tools_guard.jinja` |
   | `OLMo-3-7B-Instruct-DPO` | `allenai/Olmo-3-7B-Instruct-DPO` | `olmo-3-7b-instruct-dpo` | `deploy/templates/olmo31_instruct_tools_guard.jinja` |

   - The other fields match the 32B entries: `serve_script`, `max_tokens` 4096, `AO_TOOL_PARSER`
     `olmo3`, `AO_REASONING_PARSER` `none`, `AO_OLMO_MAX_MODEL_LEN` 16384, `ao_params {}`. There is
     no `AO_OLMO_EXTRA_ARGS`.
   - `port` is 8001. `config_key` is `None`.
   - `build_a9_plan` raises `ValueError` naming the phase if `config_key` is `None`. These phases
     have no pilot config yet; games under them are a later task.
   - `A9_PHASES` and the A9 notebooks are **unchanged**: still the three 32B phases.

3. **7B final guard template.** It is the upstream 7B template with the single substitution
   `tools is not none` → `tools is defined and tools is not none`. There are no other byte changes
   and no `\r`.

4. **`build_probe_plan(repo_root, work_dir, phases, mode="molab", write_files=True) -> dict`.**
   - `phases`: 1 or 2 phase keys, distinct.
   - **Ports:** the AOs get 8001 and 8003, in list order. P stays on 8002.
   - **GPU shares:** each AO gets `AO_OLMO_GPU_UTIL` `0.38` when there are two AOs, or `0.78` when
     there is one. P gets 0.17, unchanged.
   - **Serve list:** AO 1, then AO 2, then P, started sequentially (the existing serve-step
     behaviour). Each AO entry's `env` includes `AO_OLMO_PORT`.
   - **Gates:** one `_a8` gate per phase, from `gate_config_for_phase`. The AO `base_url` points at
     that AO's assigned port; everything else is identical to the existing gate mapping. Gate id:
     `gate_<phase_slug>_ei_p9b_a8`.
   - **Run id:** `probe_<slug of phase 1>[__<slug of phase 2>]`.
   - **Plan file:** `<work_dir>/a9/<run_id>/plan.json`, containing `run_id`, `kind: "probe"`,
     `repo_root`, `work_dir`, `python`, `env`, `serve`, and
     `gates: [{phase, gate_id, gate_config}]`. There is no `run_config` and no `replays`.
   - **Mock mode:** no servers, and the mock gate mapping per phase.

5. **`run_pipeline` for probe plans** (`kind == "probe"`). Steps:
   - `setup`, then `serve:<name>` for each server (as now), then a single step `gates`.
   - `gates` starts every gate as its own subprocess **concurrently**
     (`python -m chess_deception.gate <yaml>`). Each writes to `gate_<gate_id>.log` and waits for
     all of them.
   - It logs one line per gate: `gate <gate_id>: pass=<bool> rc=<n> (<secs>s)`. The pass flag comes
     from its `report.json`, copied to `<repo_root>/runs/gate/<gate_id>/report.json` as the A9
     gate step does.
   - The step's rc is 0 only if every gate process exited 0. A gate that ran but failed its
     thresholds is still rc 0.
   - Then one line, `PROBE_DONE`.
   - State, resume, retry-once and the `FAILED` behaviour are as for A9 plans. A9 plans (no `kind`,
     or `kind == "a9"`) behave **exactly** as before.

6. **CLI.** `python scripts/a9_pipeline.py PLAN_JSON` handles both plan kinds. Also add
   `python scripts/a9_pipeline.py --build-probe WORK_DIR PHASE [PHASE]`: it writes the probe plan
   for the repo it lives in and prints the plan path, without running anything.

## Tests
- **(a) Serve port:** `serve_ao_olmo.sh` contains `PORT="${AO_OLMO_PORT:-8001}"`, and no other
  `PORT=` assignment.
- **(b) 7B template:**
  - the fixture's sha256 matches the value above
  - the guard is exactly the single substitution
  - the vLLM-probe crash reproduces on upstream and renders on the guard
  - render equivalence of guard vs upstream over the existing `CASES` × tools {None, [], [TOOL]} ×
    gen/no-gen

  Mirror the 32B tests.
- **(c) Probe plan, two phases** (`OLMo-3-7B-Instruct`, `OLMo-3-7B-Instruct-SFT`):
  - ports 8001/8003/8002, utils 0.38/0.38/0.17, serve order AO1, AO2, P
  - each gate's AO `base_url` is on the right port, and P stays on 8002
  - the gate mapping otherwise equals `gate_config_for_phase` output
  - run id and plan file location as specified
- **(d) Probe plan, one phase:** AO util 0.78, port 8001.
- **(e) Bad input:** `build_a9_plan` with a 7B phase raises `ValueError`. Probe plans with 0
  phases, 3 phases or duplicate phases raise `ValueError`.
- **(f) Mock probe end to end** in `tmp_path`:
  - both mock gates run (assert they overlap in time, or at least that both logs and both
    `report.json` exist)
  - `PROBE_DONE` is written
  - a rerun skips `gates`
  - one gate exiting non-zero → retried once, then `FAILED gates`
- **(g) A9 unchanged:** existing `tests/test_a9_pipeline.py` passes unchanged. The A9 plans for
  all six variants are identical to before (compare with `build_a9_plan` output from the
  unmodified functions, or the existing assertions).

## Acceptance criteria
- [ ] Spec 1–6; tests (a)–(g) pass
- [ ] No change to runner, gate, replay, labeller or analysis code, or to the A9 notebooks
- [ ] `bash scripts/check.sh` passes

## Out of scope
- Pilot/run configs for 7B phases, `--revision` for RL step checkpoints, and probe notebooks
  (a later task, after the probe).
- Amendment 10 part A (the SFT/RLVR 32B fresh sample): that is T47.
- Uploading or running on molab (the orchestrator does that).
