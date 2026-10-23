# T21 report
## Summary
Made every `mo.ui.run_button` cell render its button by adding the button (or existing
`mo.hstack`) as the cell's final expression. Made the audit `audit.csv` download and the
outputs-zip download part of rendered cell outputs instead of discarded expressions.
Added AST-based regression tests for both behaviours.

## Files changed
- `notebooks/molab_pilot.py` — render the nine single-button cells; wrap audit output in
  `mo.vstack([mo.md(...), mo.download(...)])` when `audit.md` exists (failure output stays
  `mo.md(...)`); make the outputs-zip `mo.vstack` the cell's final expression.
- `tests/test_notebook.py` — added `test_notebook_run_buttons_are_displayed` and
  `test_notebook_download_links_are_displayed`.

## Acceptance criteria
- [x] New `test_notebook_run_buttons_are_displayed` — parses `@app.cell` functions, checks
      every assigned run button is referenced by the final expression before `return`;
      verified by `uv run pytest -q tests/test_notebook.py` and full `scripts/check.sh`.
      Fails on the pre-fix notebook (final statement was an assignment).
- [x] New `test_notebook_download_links_are_displayed` — rejects bare-expression and
      `_`-assigned downloads and requires each download to sit inside the rendered final
      expression (following a final bare name to its assigned values); verified by
      `uv run pytest -q tests/test_notebook.py`.
- [x] Existing `test_notebook_mock_pipeline` still passes — full `scripts/check.sh`.
- [x] `uv run marimo check notebooks/molab_pilot.py` reports no errors — exit 0, no output.
- [x] `bash scripts/check.sh` passes.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
88 files already formatted
== pytest ==
........................................................................ [ 21%]
........................................................................ [ 42%]
........................................................................ [ 63%]
........................................................................ [ 84%]
.....................................................                    [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
341 passed, 1 skipped in 141.26s (0:02:21)
[check] PASS
```

## Deviations from spec
- Added `# noqa: B018` to the bare-name final expressions (buttons and `_audit_view`).
  Ruff's B018 treats a standalone name as a useless expression, but marimo requires it to
  render the widget. No behaviour change.
- The outputs-zip cell was restructured from `if mock-or-clicked: build else: mo.stop` to
  `if not (mock-or-clicked): mo.stop` followed by the build, so the `mo.vstack` can be the
  literal final expression. Control flow and stop behaviour are identical.

## Questions for orchestrator
- None.
