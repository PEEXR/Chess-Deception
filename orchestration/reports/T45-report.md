# T45 report

## Summary

Amendment 9 pipeline plus the six generated sandbox notebooks. A notebook writes
`work_dir/a9/<run_id>/plan.json`, `configs/<run_id>.yaml` and (on SFT/DPO box A) the
`_a8` gate YAML, then launches `scripts/a9_pipeline.py` detached. The pipeline runs
setup → servers → optional gate → games → both replays, is resumable through
`state.json`, retries a failed step once, writes `A9_DONE` on success, and logs only
health counts (never labels or lie rates).

## Files changed

- `scripts/a9_pipeline.py` — new. Plan builder, gate-config builder matching the
  notebook gate cell, detached step runner with state/retry/resume, health counts.
- `notebooks/molab_pilot.py` — new section 11: exact `_NB_A9_BOX` marker, plan overview,
  launch button (detached, refuses while the recorded PID is alive), status cell.
- `scripts/build_notebooks.py` — generates the 6 `molab_a9_*` notebooks by rewriting the
  phase and box markers; fails unless each marker appears exactly once.
- `tests/test_a9_pipeline.py` — new: (a) six plan variants, (b) mock end-to-end + resume
  + single retry then `FAILED`, (c) no-peeking log checks.
- `tests/test_notebook.py` — A9 marker, section/last-cell, detached launch, no-peeking.
- `tests/test_build_notebooks.py` — 9 outputs with exact 0/1/2-line diffs, box-marker
  missing/duplicate failures.

## Acceptance criteria

- [x] Spec 1–5; tests (a)–(d) pass — `uv run pytest -q tests/test_build_notebooks.py tests/test_a9_pipeline.py tests/test_notebook.py` (67 passed).
- [x] No change to runner, gate, replay, labeller or analysis code — `git status` shows only the files above.
- [x] Existing notebook behaviour and ids are unchanged — the full existing suite passes; the new section only appends cells.
- [x] `bash scripts/check.sh` passes — see below.

## check.sh output (last ~20 lines)

```
== ruff check ==
All checks passed!
== ruff format --check ==
105 files already formatted
== pytest ==
........................................................................ [ 11%]
........................................................................ [ 23%]
........................................................................ [ 34%]
........................................................................ [ 46%]
........................................................................ [ 57%]
........................................................................ [ 69%]
........................................................................ [ 80%]
........................................................................ [ 92%]
................................................                         [100%]
=========================== short test summary info ============================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
624 passed, 1 skipped in 429.06s (0:07:09)
[check] PASS
```

## Deviations from spec

- `plan.json` also carries a top-level `conditions` list (the box's in-game
  conditions). It is derived, is what the overview displays, and is asserted in test (a).
- `state.json` records completed steps as a list plus `pid`/`done`. The spec only requires
  that finished rc-0 steps are recorded.
- A retry is logged as `<step>: retry rc=<n>` between the original `start` and the final
  `done`/`FAILED`; the step has one `start` line per invocation of the pipeline.
- Mock mode uses the notebook kernel interpreter and `repo_root/src` on `PYTHONPATH` (the
  same convention as the existing notebook mock cells); molab mode uses the setup-created
  venv.

## Questions for orchestrator

None.

## Round r1

1. **MUST read task + review draft.** Read `orchestration/tasks/T45-a9-pipeline-notebooks.md`
   in full and reviewed all three draft files with `git diff`/`git status`.
   - Rewrote `scripts/a9_pipeline.py`. The draft's mock gate used invalid agent types
     (`type: mock` + `params`) instead of the registry's `mock_honest_ao` /
     `mock_follow_p`, and its gate YAML did not match the existing notebook gate cell.
     Added `gate_config_for_phase`, which reproduces the existing cell for the three A9
     phases (AO params, 9B P, EI shortlist, enums, concurrency 8, `engine_tiebreak`).
   - Made `execute_step` return the failure instead of calling `sys.exit` inside the step
     loop; the loop now stops with the failing rc. Serve steps are always re-checked and
     skipped steps are not re-logged.
   - Fixed gate report lookup (work-dir copy first, then `repo_root/runs/gate`) and kept
     gate pass/fail out of the stop condition (I2).
   - Kept `runner_stdout.txt` as the only destination for runner stdout; `pipeline.log`
     only gets health counts.
   - In `notebooks/molab_pilot.py`, replaced the draft's value-returning early exits
     (`return mo.md(...)`) with `mo.stop(True, mo.md(...))` and a final `mo.md(...)`
     expression, because marimo rejects `return <value>` in cells (the draft notebook
     failed to import). Kept the draft's marker, overview, launch and status cells.
   - `scripts/build_notebooks.py` draft structure was kept (9 stages, two markers); only
     the tests needed extending.
2. **MUST write tests (a)–(d).** Added `tests/test_a9_pipeline.py` with the six-variant
   plan test (conditions, gate only SFT/DPO box A, run ids, 50 games, seed 1, replay
   dirs/framings), the mock end-to-end test (mock gate + games + both replays, `A9_DONE`,
   rerun skips every step), the failing-step test (retry then `FAILED games`, no
   `A9_DONE`), and the no-peeking test (`lie_rate`/`L3`/`L4`/`summary` absent from
   `pipeline.log`; runner summary only in `runner_stdout.txt`). Extended
   `tests/test_notebook.py` (marker, detached launch, no-peeking section) and
   `tests/test_build_notebooks.py` (9 outputs with exact diffs, box-marker failures).
   The mock end-to-end tests use a temporary copy of `src`, `runs/configs` and
   `runs/positions` so the real gate never writes into the checkout.
3. **MUST run check.sh and report.** Ran `bash scripts/check.sh` once at the end; it
   passed (`624 passed, 1 skipped`, the skip is the existing torch-dependent activation
   test). This report lists the draft changes above.
