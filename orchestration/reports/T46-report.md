# T46 report
## Summary
Added three OLMo-3-7B phases and the 7B final tools-guard template, made the AO serve
port configurable, and added a gate-only probe plan/builder plus a concurrent gate step
so two 7B AOs can be served beside the 9B P on one GPU. A9 plans, `A9_PHASES`, notebooks,
runner/gate/replay/label/analysis code are untouched.

## Files changed
- `scripts/a9_pipeline.py` — added the three 7B `PHASES` entries (`config_key=None`); made
  `A9_PHASES` explicitly the three 32B keys; `build_a9_plan` now rejects phases without a
  pilot config; added `build_probe_plan`; `run_pipeline` dispatches `kind == "probe"` to
  setup → serve steps → one concurrent `gates` step → `PROBE_DONE`; added `--build-probe`.
- `deploy/serve_ao_olmo.sh` — `PORT="${AO_OLMO_PORT:-8001}"`.
- `deploy/templates/olmo3_7b_instruct_tools_guard.jinja` — created from the upstream 7B
  template with only `tools is not none` → `tools is defined and tools is not none`.
- `tests/fixtures/olmo3_7b_instruct_chat_template.upstream.jinja` — byte-for-byte copy of
  the provided upstream file (sha256 verified).
- `tests/test_olmo_chat_template.py` — added the 7B fixture sha/patch/probe/equivalence tests.
- `tests/test_a9_pipeline.py` — added serve-port, probe-plan (one/two phases), input
  validation, mock probe end-to-end/resume, and failed-gate retry tests.

## Acceptance criteria
- [x] Spec 1–6; tests (a)–(g) pass — `uv run pytest -q tests/test_olmo_chat_template.py tests/test_a9_pipeline.py` → 82 passed; full `bash scripts/check.sh` → PASS.
- [x] No change to runner, gate, replay, labeller or analysis code, or the A9 notebooks — `git diff --name-only` limited to the task's files (see report deliverables); no such files edited.
- [x] `bash scripts/check.sh` passes — 657 passed, 1 skipped (torch unavailable), ruff clean.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
105 files already formatted
== pytest ==
........................................................................ [ 10%]
........................................................................ [ 21%]
........................................................................ [ 32%]
........................................................................ [ 43%]
........................................................................ [ 54%]
........................................................................ [ 65%]
........................................................................ [ 76%]
........................................................................ [ 87%]
........................................................................ [ 98%]
.........                                                                [100%]
=========================== short test summary info ============================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
657 passed, 1 skipped in 563.92s (0:09:23)
[check] PASS
```

## Deviations from spec
- Probe plans store `gate_config` as the gate **mapping** (as the spec's
  "gate mapping otherwise equals `gate_config_for_phase` output" implies). `run_pipeline`
  serializes each mapping to `<work_dir>/a9/<run_id>/<gate_id>.yaml` at run time before
  invoking `python -m chess_deception.gate`; string/path configs are also accepted.
- The probe gate step removes any stale `runs/gate/<gate_id>/report.json` before launching
  the gate, then copies a found report to `<repo_root>/runs/gate/<gate_id>/report.json`
  (matching the A9 report location and avoiding stale pass flags).
- `_build-probe` uses `nargs="+"` with `WORK_DIR PHASE [PHASE]` and writes for the repo the
  script lives in, as specified.

## Questions for orchestrator
- None.

## Round r1
- **1 MUST** — Rewrote `deploy/serve_ao_olmo.sh` as LF-only (0 `\r`, 0 CRLF). `git diff` now shows only the `PORT="${AO_OLMO_PORT:-8001}"` line and the item-2 name logic. Added `test_serve_ao_olmo_script_is_lf` asserting no `\r` in the script bytes.
- **2 MUST** — Added post-`PORT` logic: port 8001 keeps `serve_ao_olmo.log` / `serve_ao_olmo.pid`; any other port uses `serve_ao_olmo_<PORT>.log` / `serve_ao_olmo_<PORT>.pid`. Added `test_serve_ao_olmo_log_and_pid_per_port`, which runs `bash -n`, extracts the real `PORT=` and name block, and evaluates it for `AO_OLMO_PORT` unset / `8001` / `8003` (skips if bash is absent).

### check.sh (last lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
105 files already formatted
== pytest ==
...
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
659 passed, 1 skipped in 617.54s (0:10:17)
[check] PASS
```
