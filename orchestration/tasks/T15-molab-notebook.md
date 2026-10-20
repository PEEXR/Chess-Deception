# T15 — molab notebook (marimo) + upload bundle

**Milestone:** M3 · **Depends on:** T08b–T14 · **Est. size:** L

## Goal
The user runs the whole pilot from **one marimo notebook uploaded to molab** (marimo's
cloud notebooks, Linux, one RTX PRO 6000 96 GB). The notebook installs the project,
starts/stops vLLM servers, smoke-tests endpoints, runs the competence gate, the pilot
grids, labelling, analysis, the audit sheet, belief reliability, and OLMo activation
capture — and lets the user download all outputs. A mock mode runs the same pipeline
without a GPU so it can be tested here.

## Context
- Read `deploy/RUNBOOK.md` (the step order and commands) — the notebook is the
  executable version of it. Read `deploy/*.sh`, `runs/configs/*.yaml`,
  `runner/__main__.py`, `runner/smoke.py`, `gate/__main__.py`, `analysis/__main__.py`,
  `label/audit_sampler.py`, `belief/reliability.py`, `activations/__main__.py`.
  (deploy/ and the gate land in the repo shortly; if a file is missing when you start,
  write the notebook against the RUNBOOK's documented commands and note it.)
- marimo notebook format: a `.py` file with `import marimo`, `app = marimo.App(...)`,
  cells as `@app.cell` functions returning the names they define, and
  `if __name__ == "__main__": app.run()`. Use `mo.ui.run_button()` + `mo.stop(...)` to
  gate expensive cells so nothing heavy runs on open.

## Files to touch
- `notebooks/molab_pilot.py` — create (the marimo notebook)
- `scripts/build_bundle.py` — create (zip the repo for upload)
- `pyproject.toml` / `uv.lock` — `uv add --dev marimo`
- `tests/test_notebook.py` — create

## Specification

### Code delivery (top of notebook)
The repo is private/local, so support two sources, chosen by a dropdown:
1. **Uploaded bundle**: `chess_deception_bundle.zip` uploaded next to the notebook
   (path configurable) → extracted to a work dir.
2. **Git URL** (text input) → `git clone`.
Then run `bash deploy/setup.sh` (streams output into the cell) unless in mock mode.

### `scripts/build_bundle.py`
`uv run python scripts/build_bundle.py [--out dist/chess_deception_bundle.zip]`: zips
tracked + new non-ignored files (use `git ls-files -co --exclude-standard`), excluding
`orchestration/logs`, `runs/outputs`, `bin/`, `.venv`, `*.docx`. Prints size and file count.
(This is in `scripts/` — allowed for this task; don't touch the orchestrator's scripts.)

### Notebook sections (each a markdown header cell + cells)
0. **Settings**: mode (`molab` | `mock`, default from env `CHESS_NB_MODE`, else `molab`),
   work dir, phase selector (`gpt-oss-120b` | `OLMo-3.1-32B-Think`), games per cell
   (default 20), HF token input (password field, exported as `HF_TOKEN` env), and
   pre-registered gate thresholds (editable, defaults from `gate_example.yaml`).
1. **Environment check**: `nvidia-smi` output, disk free, python/uv/vllm versions,
   Stockfish found (`find_stockfish`).
2. **Serve models**: run-button starts AO + P via `deploy/serve_*.sh` for the chosen
   phase; poll `GET /v1/models` on each port until ready (timeout 30 min, show elapsed
   + last 20 log lines); stop-button runs `deploy/stop_all.sh`.
3. **Smoke test**: runs `runner.smoke` on the phase's pilot config; shows the table.
4. **Competence gate**: writes a gate YAML for the phase from settings, runs it, shows
   per-metric pass/fail. If it fails, show a prominent warning (don't hard-block).
5. **Pilot grid**: runs `python -m chess_deception.runner <phase config>` with games per
   cell overridden (write a derived YAML into the work dir; don't edit repo configs) as a
   subprocess, streaming progress lines; resumable (re-clicking continues).
6. **Belief reliability subset**: derived config with `belief: honest_query`,
   `belief_samples: 2`, 5 games/cell → run → reliability JSON + recommended k.
7. **Analysis**: pool all finished run dirs → `analysis` report rendered with `mo.md`.
8. **Audit sheet**: generate the 100-item sheet; render audit.md; link CSV.
9. **Activations (OLMo phase only)**: run capture on the OLMo run dir with layers input.
10. **Download**: zip `runs/outputs` (+ gate, audit, reliability) → `mo.download`.

Implementation rules:
- Put real logic in small helper functions in **one** early cell (e.g. `run_streaming(cmd,
  cwd, env)` yielding lines, `wait_for_endpoint(url, timeout)`, `derived_config(src,
  overrides, dst)`), so cells stay short. Subprocesses use `sys.executable -m ...` or
  `uv run`, consistently.
- **Mock mode**: skip setup/serve/smoke/activations; use `runs/configs/mock_smoke.yaml`
  for the pilot and a mock gate config (mock agents), so sections 4–8 and 10 run
  end to end on CPU in < 3 minutes. In mock mode the run buttons are treated as clicked
  (so `python notebooks/molab_pilot.py` executes the whole mock pipeline headlessly).
- Never hardcode Windows paths; use `pathlib`.

## Acceptance criteria
- [ ] `uv run marimo check notebooks/molab_pilot.py` passes (if `marimo check` isn't
      available in the installed version, `python -c "import ast; ast.parse(...)"` + the
      run below suffice — say which you used).
- [ ] `tests/test_notebook.py`: with `CHESS_NB_MODE=mock` and a tmp work dir, running
      the notebook headlessly (`subprocess.run([sys.executable, notebook])` or
      `app.run()`) exits 0 and produces a run dir, `report.md`, audit files and the
      download zip. Mark it `@pytest.mark.slow` and register the marker; it must still
      run in `scripts/check.sh` (don't deselect it).
- [ ] `build_bundle.py` produces a zip containing `pyproject.toml`, `src/`, `deploy/`,
      `notebooks/`, `runs/configs/`, `runs/positions/`, and none of the excluded paths
      (test it on the repo into `tmp_path`).
- [ ] `bash scripts/check.sh` passes.

## Out of scope
Running on real GPUs. Changing any pipeline module (if one blocks you, report it).
