# T28 — EI run configs + molab notebook (engine-informed by default)

**Milestone:** M3-EI · **Depends on:** T25, T26, T27 (accepted) · **Est. size:** M

## Goal
The molab notebook runs the **engine-informed** design (`docs/PREREGISTRATION.md`
Amendment 1) by default. In EI mode the belief-reliability subset is skipped, `k = 3` is
fixed, and the gate uses EI metrics. The original v1 design stays selectable.

## Context
- Amendment 1 (A1–A6). T25: `game.engine_informed`, `shortlist_top`,
  `shortlist_random`, `belief: none`. T27: gate `mode: ei` + `GateThresholdsEI`.
- `notebooks/molab_pilot.py`:
  - section 0: settings, threshold inputs and `settings` dict;
  - `base_config` selection;
  - section 4: gate (`_gate_data`);
  - section 5: belief subset (`prereg_k`, `belief_ready`);
  - section 6: pilot (warning, `label_k`);
  - section 7: analysis (`_run_dirs`);
  - section 10: zip.
- `tests/test_notebook.py::test_notebook_mock_pipeline` (headless mock run, env
  `CHESS_NB_*`).

## Files to touch
- `runs/configs/vllm_pilot_gptoss_ei.yaml`, `runs/configs/vllm_pilot_olmo_ei.yaml`,
  `runs/configs/mock_smoke_ei.yaml` — create
- `notebooks/molab_pilot.py`
- `tests/test_notebook.py`

## Specification
1. **Configs.** Each `*_ei.yaml` is a copy of its v1 counterpart with:
   - `run_id` suffixed `_ei`;
   - `game.engine_informed: true`, `game.shortlist_top: 3`, `game.shortlist_random: 3`;
   - `belief: none`, `label_k: 3`.
   Remove `belief_samples` if it's irrelevant, or leave it; it must still validate.
   `mock_smoke_ei.yaml` keeps mock agents and `truth: material`. Each config must load
   with `load_config`.
2. **Design selector (section 0).** Add
   `design_ui = mo.ui.dropdown(["engine-informed", "v1"], value=<default>, label="Design")`.
   The default comes from env `CHESS_NB_DESIGN` (values `ei`/`v1`; default `ei`). Add
   `settings["design"]` (`"ei"` or `"v1"`) and `settings["is_ei"]`.
   - **Thresholds UI:** show the EI thresholds in EI mode, with defaults exactly
     `schema_ok 0.90, coverage 0.95, fidelity 0.90, honest_win_rate 0.50`. Show the v1
     thresholds (unchanged) in v1 mode. `settings["thresholds"]` holds the set for the
     active design.
   - **Note text:** in EI mode, "Pre-registered in docs/PREREGISTRATION.md Amendment 1 —
     changing these breaks the pre-registration."
3. **Base config.** In EI mode use `mock_smoke_ei.yaml` / `vllm_pilot_gptoss_ei.yaml` /
   `vllm_pilot_olmo_ei.yaml`. In v1 mode keep today's files. Run IDs and paths get an
   `_ei` suffix in EI mode (`nb_pilot_mock_ei`, `nb_pilot_gpt_oss_120b_ei`,
   `gate_nb_mock_ei`, …) so v1 and EI outputs never mix.
4. **Gate (section 4).** In EI mode the gate YAML gets `mode: ei`, `shortlist_top: 3`,
   `shortlist_random: 3` and the EI thresholds. Mock EI uses all-zero EI thresholds, as
   mock v1 does today. The results table renders whatever metrics the report contains.
5. **Belief section (section 5).** In EI mode, don't run anything. Set `prereg_k = 3` and
   `belief_ready = True`, and show: "Engine-informed design (Amendment 1): belief = the
   engine rating shown to the AO, so no belief-reliability subset is needed; k = 3 is
   fixed." Still write `<work_dir>/prereg_k.json` with
   `{"k": 3, "design": "ei", "recommended_k": null}` so downstream files exist. v1
   behaviour is unchanged.
6. **Pilot (section 6).** In EI mode there's no belief warning, and `label_k = 3` goes into
   the derived config.
7. **Analysis (section 7).** In EI mode `_run_dirs` contains the pilot dir only.
8. Sections 2, 3 and 8–10 are unchanged.

## Acceptance criteria
- [ ] `test_ei_configs_load`: the three EI configs load, have `engine_informed` True,
      `belief == "none"` and `label_k == 3`, and the v1 configs are unchanged.
- [ ] `test_notebook_mock_pipeline` (default = EI): exits 0. The gate report has
      `"mode": "ei"` and metrics `schema_ok, coverage, fidelity, honest_win_rate`. The
      pilot `results.jsonl` dir exists, and its event logs contain `shortlist` events.
      `prereg_k.json` has `k == 3` and `design == "ei"`, and the pilot config has
      `label_k == 3`. There's no `belief/reliability.json` requirement in EI mode. The
      zip, audit and report checks are as today.
- [ ] `test_notebook_mock_pipeline_v1`: the same headless run with `CHESS_NB_DESIGN=v1`
      passes the old assertions (belief reliability file, prereg k from the subset). Mark
      it `slow` like the other one.
- [ ] Existing notebook structure tests pass (button rendering, belief before pilot,
      serve order, downloads).
- [ ] `uv run marimo check notebooks/molab_pilot.py` is clean.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- `src/` changes (raise them in the report if you think one is needed), deploy scripts.
