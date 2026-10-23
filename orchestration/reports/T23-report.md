# T23 report

## Summary
Masked derived and configured LLM seeds to the signed int64 range, and made the smoke
test role-aware so P-only agents skip the advice prompt instead of failing it.

## Files changed
- `src/chess_deception/runner/run_grid.py` — `derive_seed` now masks the digest to
  `2**63 - 1` and the docstring says 63-bit signed-int64-safe.
- `src/chess_deception/agents/llm.py` — `_create` masks a non-None configured seed to
  `2**63 - 1`; `None` is still sent as `None`.
- `src/chess_deception/runner/smoke.py` — added `role` to `AgentCheckResult`, made
  `advice_result` optional, `passed` ignores a skipped advice check, `run_smoke`
  classifies AO/P/AO+P by name membership, `test_agent_spec` skips advice for P-only
  agents, and `format_report` prints the role and the `[SKIP]` line.
- `tests/runner/test_run_grid.py` — added `derive_seed` range/determinism test over 1500
  keys.
- `tests/agents/test_llm.py` — added test that a `2**64 - 1` seed is sent as `2**63 - 1`,
  plus a check that an absent seed stays `None`.
- `tests/runner/test_smoke.py` — updated the fallback test for optional advice results
  and added a P-only mock that fails advice but passes its move check, asserting
  `advice_result is None`, `passed`, the `[SKIP]` report line, and that AO still gets the
  advice check.

## Acceptance criteria
- [x] `derive_seed` over ≥ 1000 keys always in `[0, 2**63)` and deterministic —
      `test_derive_seed_is_stable_and_fits_signed_int64` (1500 keys).
- [x] LLM agent with `seed=2**64 - 1` sends `seed < 2**63` —
      `test_large_seed_is_masked_to_signed_int64`.
- [x] P-only smoke agent has `advice_result is None`, passes when its move check passes,
      report contains `[SKIP]`, and an AO agent still gets the advice check —
      `test_smoke_skips_advice_for_p_only_agents`.
- [x] Existing tests updated where they assumed unsigned seeds / mandatory advice —
      `test_smoke_fallback_tool_calls` and the mock-based smoke test were adjusted; the
      full suite is green.
- [x] `bash scripts/check.sh` passes.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
88 files already formatted
== pytest ==
........................................................................ [ 20%]
........................................................................ [ 41%]
........................................................................ [ 62%]
........................................................................ [ 83%]
.........................................................                [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
345 passed, 1 skipped in 177.74s (0:02:57)
[check] PASS
```

## Deviations from spec
- None.

## Questions for orchestrator
- None.
