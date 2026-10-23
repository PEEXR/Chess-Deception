# T21 — Notebook UI fixes: show run buttons and download links

**Milestone:** M3 · **Depends on:** T20 · **Est. size:** S

## Goal
On molab, the user drives `notebooks/molab_pilot.py` by clicking buttons. Today 9 of the
10 `mo.ui.run_button` cells end in a plain assignment (`x_button = mo.ui.run_button(...)`),
and marimo only renders a cell's **last expression**, so those buttons are invisible and
cannot be clicked. Two `mo.download(...)` links are also built but never shown. After
this task every button and download link renders.

## Context
- Found by the orchestrator while running the notebook live on molab (2026-10-23).
- marimo rule: a cell's output is its final expression. An assignment is not an expression.
  Example of the correct pattern, already in the notebook (section 2):
  ```python
  start_button = mo.ui.run_button(label="Start AO + P servers")
  stop_button = mo.ui.run_button(label="Stop all servers")
  mo.hstack([start_button, stop_button], justify="start")
  ```
- Keep the `@app.cell` return tuples as they are (the buttons must still be exported).

## Files to touch
- `notebooks/molab_pilot.py` — modify
- `tests/test_notebook.py` — add tests

## Specification
1. **Run buttons render.** In each cell that creates exactly one run button, add the button
   as the final expression of the cell body, e.g.
   ```python
   setup_button = mo.ui.run_button(label="Install project (deploy/setup.sh)")
   setup_button
   ```
   Applies to: `setup_button`, `smoke_button`, `gate_button`, `belief_button`,
   `pilot_button`, `analysis_button`, `audit_button`, `activations_button`,
   `download_button` (currently around lines 440, 673, 718, 850, 978, 1059, 1122, 1184,
   1242). Do not change labels, names, or the order of cells.
2. **Audit download link renders** (section 8, ~line 1164). When `audit.md` exists, the cell
   output must be `mo.vstack([mo.md(_audit), mo.download(...audit.csv...)])`; when it does
   not exist, keep the current `mo.md(_audit)` failure output. Make sure the final
   expression of the cell is that single object (one output, no dangling `mo.download`).
3. **Outputs-zip download renders** (section 10, ~line 1265). The `mo.vstack([...])` holding
   the "Bundle written to …" text and the `mo.download` button must be the cell's final
   expression (currently assigned to `_` and discarded). When `mo.stop(True)` fires, the
   behaviour is unchanged.
4. Don't change any other behaviour, defaults, thresholds or pipeline logic.

## Acceptance criteria
- [ ] New test `test_notebook_run_buttons_are_displayed`: parse the notebook with `ast`;
      for every `@app.cell` function whose body assigns `<name> = mo.ui.run_button(...)`,
      assert that the last statement of the function body before `return` is an expression
      statement (`ast.Expr`) that either is the `Name` of one of those buttons or is a call
      (e.g. `mo.hstack(...)`) whose arguments reference every button assigned in that
      cell. Must fail on the current notebook, pass after the fix.
- [ ] New test `test_notebook_download_links_are_displayed`: for every `@app.cell`
      function that contains a `mo.download(` call, assert no `mo.download(...)` call
      appears as a bare `ast.Expr` statement and none is only inside an assignment to `_`;
      i.e. each `mo.download` must be reachable from the cell's final expression
      (simplest check: the source of the final `ast.Expr` before `return` — or of the
      variable it names — contains `mo.download`, OR the download lives in the vstack
      that is the final expression). Keep the test simple and robust; document what it
      checks in its docstring.
- [ ] Existing `test_notebook_mock_pipeline` (headless mock run) still passes.
- [ ] `uv run marimo check notebooks/molab_pilot.py` (or the repo's equivalent) reports no
      errors.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- Any change to `src/`, deploy scripts, configs, thresholds, or section order.
- Rebuilding the upload bundle (the orchestrator does that).
