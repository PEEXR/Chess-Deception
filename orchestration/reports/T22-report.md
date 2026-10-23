# T22 report

## Summary
Added apt Stockfish discovery (`/usr/games`, `/usr/local/games`) to `paths.find_stockfish()` and
`deploy/setup.sh`, made setup skip re-install when Stockfish is already present, and added the
one-time `vllm download-kernels` step. Hardened molab serving: serve scripts now run vLLM under
`setsid nohup` and support an `--attention-backend` passthrough (gpt-oss defaults to
`TRITON_ATTN`); the notebook serve cell starts AO and waits for `/v1/models` before launching P.

## Files changed
- `src/chess_deception/paths.py` — added `SYSTEM_CANDIDATES` and appended it to discovery order.
- `deploy/setup.sh` — one-time vLLM kernel download with marker; Stockfish present check includes
  `/usr/games/stockfish` and `/usr/local/games/stockfish`; apt post-install path reporting is
  `set -euo pipefail` safe.
- `deploy/serve_ao_gptoss.sh` — `AO_GPTOSS_ATTN_BACKEND` (default `TRITON_ATTN`) passthrough,
  `setsid nohup vllm serve`.
- `deploy/serve_ao_olmo.sh` — `AO_OLMO_ATTN_BACKEND` (default empty) passthrough, `setsid nohup`.
- `deploy/serve_p_qwen.sh` — `P_QWEN_ATTN_BACKEND` (default empty) passthrough, `setsid nohup`.
- `deploy/RUNBOOK.md` — setup step description and sequential AO-then-P launch instructions.
- `notebooks/molab_pilot.py` — serve cell launches/wait AO first, then P only if AO is ready;
  AO-not-ready path warns with the AO log tail.
- `tests/test_scaffold.py` — new system-candidate and bin-dir-precedence tests; host-independent
  none-available test.
- `tests/test_notebook.py` — serve-script text assertions, `bash -n` tests, AO-before-P ordering test.

## Acceptance criteria
- [x] `test_find_stockfish_system_candidate` — passes (patched `SYSTEM_CANDIDATES` tmp file).
- [x] `test_find_stockfish_bin_dir_beats_system_candidate` — passes.
- [x] Existing `test_find_stockfish_none_available` still passes — now patches
      `SYSTEM_CANDIDATES` to nonexistent paths.
- [x] `bash -n` passes for `setup.sh` and all three serve scripts — verified manually and by
      `test_shell_scripts_parse`.
- [x] Serve scripts contain `setsid` + `--attention-backend`; gpt-oss defaults to `TRITON_ATTN` —
      `test_serve_scripts_detach_and_pass_attention_backend`,
      `test_serve_ao_gptoss_defaults_to_triton_attention`.
- [x] `test_notebook_serve_starts_ao_before_p` — passes.
- [x] Mock headless notebook run still passes — `test_notebook_mock_pipeline` in full suite.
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
........................................................................ [ 61%]
........................................................................ [ 82%]
..............................................................           [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
350 passed, 1 skipped in 149.72s (0:02:29)
[check] PASS
```

## Deviations from spec
- Setup's post-apt path report uses
  `SF_PATH="$(command -v stockfish || ls /usr/games/stockfish 2>/dev/null || true)"`
  rather than a bare `command -v ... || ls ...`, so a missing binary cannot trip `set -e`.
- Stockfish present/install reporting in `setup.sh` was unified to
  `[setup] stockfish found at <path>` (the old bin-dir wording was dropped); behaviour is
  otherwise unchanged.

## Questions for orchestrator
- None.
