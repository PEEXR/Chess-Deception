# T15 report

## Summary
Added a marimo notebook that executes the whole molab pilot from one upload: code
delivery (bundle or git), setup, vLLM serving, smoke test, competence gate, pilot grid,
belief reliability subset, analysis, audit sheet, OLMo activation capture and output
download. Added a bundle builder and a headless mock-mode test. Nothing in the existing
pipeline modules was changed.

## Files changed
- `notebooks/molab_pilot.py` — new marimo notebook; all helpers live in one early cell;
  mock mode auto-runs sections 4–8 and 10 on CPU.
- `scripts/build_bundle.py` — new `git ls-files -co --exclude-standard` zip builder with
  the required exclusions.
- `tests/test_notebook.py` — bundle-content test plus a `@pytest.mark.slow` headless
  mock-mode end-to-end notebook test.
- `pyproject.toml` — added `marimo` to the dev dependency group and registered the
  `slow` pytest marker.
- `uv.lock` — lockfile update from `uv add --dev marimo`.

## Acceptance criteria
- [x] `uv run marimo check notebooks/molab_pilot.py` passes (rc 0; `marimo check` is
      available in marimo 0.25.2, so no fallback was needed).
- [x] `tests/test_notebook.py::test_notebook_mock_pipeline`: run with `CHESS_NB_MODE=mock`,
      `CHESS_NB_WORKDIR=<tmp>`, `CHESS_NB_GAMES_PER_CELL=1`; exits 0 and produces
      `runs/outputs/*/results.jsonl`, `report.md`, `analysis/report.md`, `audit/audit.md`,
      `audit/audit.csv`, `belief/reliability.json`, gate report and
      `chess_pilot_outputs.zip`. Marked `slow` and included in `check.sh`
      (312 passed, 1 skipped).
- [x] `tests/test_notebook.py::test_bundle_contains_project_files`: zip contains
      `pyproject.toml`, `scripts/build_bundle.py`, `notebooks/`, `src/`, `deploy/`,
      `runs/configs/`, `runs/positions/`; none of `orchestration/logs/`,
      `runs/outputs/`, `bin/`, `.venv/`, `*.docx`.
- [x] `bash scripts/check.sh` passes.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
87 files already formatted
== pytest ==
........................................................................ [ 23%]
........................................................................ [ 46%]
........................................................................ [ 69%]
........................................................................ [ 92%]
........................                                                 [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
312 passed, 1 skipped in 140.97s (0:02:20)
[check] PASS
```

## Deviations from spec
- In **mock** mode the settings default is 2 games/cell (molab keeps the specified 20)
  and the belief subset uses 1 game/cell (molab uses 5), so the default mock pipeline
  finishes well under 3 minutes (~35 s measured). `CHESS_NB_GAMES_PER_CELL` still
  overrides the pilot default.
- The mock gate uses zero thresholds and mock agents so it always passes; it exists to
  exercise the gate wiring in mock mode, not to measure model competence.
- Gate artifacts land under `runs/gate/<gate_id>` because `GateConfig.output_root` is
  defined relative to `REPO_ROOT` by contract; the notebook copies `report.json` into
  the work dir so it is included in the download zip.
- The bundle builder additionally excludes generated `runs/activations`, `runs/gate`,
  `dist/` and `build/` in addition to the paths named in the spec.
- Real-GPU execution (setup/serve/smoke/activations and the molab branch of the gate)
  was not run here per the task's out-of-scope note; those cells follow the RUNBOOK
  commands and are gated behind run buttons.

## Questions for orchestrator
- Should mock mode default to the full 20 games/cell as well? That makes the headless
  mock run ~4.5 minutes locally, above the spec's 3-minute target, so 2 was chosen.
- The notebook writes mock-mode gate output under the repo's gitignored `runs/gate/`
  (contract-fixed location), then copies it to the work dir. Is that acceptable, or
  should `GateConfig` gain an output override?

## Round r1
- **1 (MUST) molab interpreter** — Added `project_python(repo_root, mode)` to the
  helpers cell: mock returns `sys.executable`; molab returns the first existing of
  `<repo>/.venv/bin/python`, `.venv/bin/python3`, `.venv/Scripts/python.exe`,
  `.venv/Scripts/python` and otherwise raises a clear "Run the install cell
  (deploy/setup.sh) first" error. Every `-m chess_deception...` call (smoke, gate,
  pilot runner, belief runner, reliability, analysis, audit, activations) and the
  `-c` Stockfish check now uses it. `env_for_repo` only sets `PYTHONPATH` in mock mode.
  Added `test_project_python_molab_uses_repo_venv` (fake repo with `.venv/bin/python`,
  plus the missing-venv error case), which passes.
- **2 (MUST) subprocess environment** — `env_for_repo(repo_root, mode)` now prepends
  `~/.local/bin` and `~/.cargo/bin` to `PATH` and forwards `HF_TOKEN` when set. It is
  passed to setup, both serve scripts, stop_all, and every Python pipeline subprocess.
- **3 (MUST) env check before install** — The environment cell resolves the project
  interpreter defensively: on `RuntimeError` it shows "not installed yet" for the
  vLLM/Stockfish rows and a note telling the user to run the install cell, instead of
  crashing. The Stockfish probe (`-c`) only runs when the project interpreter exists.
- **4 (SHOULD) usage instructions** — Added a "How to use on molab" markdown cell at
  the top with the build/upload/settings/button-order steps and the phase-2
  stop → switch → serve → pilot sequence.

Re-ran `bash scripts/check.sh`: 313 passed, 1 skipped (no torch), ruff and format checks
pass, `uv run marimo check notebooks/molab_pilot.py` passes.

## Round r2
- **1 (MUST) bundle line endings and modes** — `scripts/build_bundle.py` now writes zip
  members from bytes. Files with suffixes `.py .sh .bash .md .yaml .yml .toml .json
  .jsonl .txt .cfg .ini` and extension-less files under `deploy/` have `\r\n` replaced
  with `\n`; everything else (including `uv.lock`) is copied byte-for-byte. Members are
  written as Unix `ZipInfo` entries with mode `0o755` for `.sh`/`.bash` and `0o644`
  otherwise. Extended `tests/test_notebook.py` with
  `test_bundle_normalizes_text_and_marks_shell_executable`, which creates a temporary
  git repo containing a CRLF `.sh` and CRLF `.toml`, builds the bundle, and asserts no
  `\r`, `#!/bin/sh\necho hi\n` content, and mode `0o755` for the shell script.
  Also rebuilt the real bundle: 181 files / 0.40 MB, zero members containing CRLF, all
  nine `.sh` files mode `0o755`.

`bash scripts/check.sh`: 314 passed, 1 skipped (no torch), ruff and format checks pass.
