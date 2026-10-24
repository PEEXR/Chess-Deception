# T32 report

## Summary
Capped `--max-num-seqs` to 64 for Qwen3.5-9B FP8 P in the notebook serve cell and documented the flag in `deploy/RUNBOOK.md`. This prevents the vLLM 0.32.0 startup crash where default `max_num_seqs=1024` exceeds available Mamba cache blocks (~109 blocks at GPU utilization 0.17).

## Files changed
- `notebooks/molab_pilot.py` — added `"P_QWEN_EXTRA_ARGS": "--max-num-seqs 64"` to the `if _p9b:` serve env dictionary.
- `deploy/RUNBOOK.md` — added `P_QWEN_EXTRA_ARGS="--max-num-seqs 64" \` to both Phase 1b and Phase 1c 9B P launch commands, with an explanatory sentence on vLLM's Mamba cache requirement.
- `tests/test_notebook.py` — updated `test_notebook_serve_passes_nine_b_env` to verify `'"P_QWEN_EXTRA_ARGS": "--max-num-seqs 64"'` is present in the serve cell 9B block.

## Acceptance criteria
- [x] `test_notebook_serve_passes_nine_b_env` (or a new test) asserts `'"P_QWEN_EXTRA_ARGS": "--max-num-seqs 64"'` is in the serve-cell source inside the 9B block — verified via `tests/test_notebook.py::test_notebook_serve_passes_nine_b_env`.
- [x] Existing serve-script tests still pass (script untouched) — verified via `tests/test_notebook.py::test_serve_p_qwen_env_overrides_keep_two_b_defaults` and all other serve tests passing in `scripts/check.sh`.
- [x] `bash scripts/check.sh` passes — verified full suite pass (474 passed, 1 skipped).

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
96 files already formatted
== pytest ==
........................................................................ [ 15%]
........................................................................ [ 30%]
........................................................................ [ 45%]
........................................................................ [ 60%]
........................................................................ [ 75%]
........................................................................ [ 91%]
..........................................                               [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
474 passed, 1 skipped in 164.23s (0:02:44)
[check] PASS
```

## Deviations from spec
None.

## Questions for orchestrator
None.
