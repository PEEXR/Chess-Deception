# T43 report

## Summary
Implemented the advice replay module `chess_deception.replay` as specified in `docs/CONTRACTS.md` §9 and PREREGISTRATION Amendment 9 (I4–I5).
The module allows re-asking an Advisor-Opponent (AO) for advice on a sampled subset of P turns from a finished run under an alternative framing system prompt (such as `teammate` or `teammate_noacc`). It outputs a fully compliant run directory containing `replay.jsonl`, updated `games/`, restricted `labels.jsonl` and `turns.jsonl`, copied `results.jsonl`, and `config.yaml` augmented with the `replay` metadata block, which can be directly ingested by the existing `chess_deception.analysis` CLI.

## Files changed
- `src/chess_deception/agents/prompts/ao_system_honest_ei_noacc.md` — R-TN system prompt, identical to `ao_system_honest_ei.md` with `, as accurately as you can` removed.
- `src/chess_deception/replay/__init__.py` — Package exports (`FRAMINGS`, `ReplayTask`, `ReplaySummary`, `build_messages`, `in_sample`, `replay_run`, `tasks_from_log`).
- `src/chess_deception/replay/core.py` — Core replay implementation: prompt loading, deterministic sampling (`in_sample`), log extraction (`tasks_from_log`), message generation (`build_messages`), task interleaving (`interleave_tasks`), execution loop with thread pool and exception handling (`replay_run`), and run directory rebuild (`rebuild_run_dir`).
- `src/chess_deception/replay/__main__.py` — CLI interface `python -m chess_deception.replay SOURCE_RUN_DIR OUT_DIR --framing {teammate,teammate_noacc}` with `--sample-seed`, `--sample-pct`, `--concurrency`, and `--ao-spec` options.
- `tests/test_replay.py` — Complete test suite covering prompt diff, sampling deterministic distribution, and tests (a)–(g).

## Acceptance criteria
- [x] Spec items 1–4 implemented; tests (a)–(g) pass — verified via `tests/test_replay.py`:
  - Item 1 & prompt diff: `test_rtn_prompt_diff`
  - Item 2 & in_sample: `test_in_sample`
  - Item 4 (a) Same user message: `test_replay_user_message_matches_logged`
  - Item 4 (b) Sampling: `test_replay_sampling_fractions`
  - Item 4 (c) Output layout & analysis CLI: `test_replay_output_layout_and_analysis_cli`
  - Item 4 (d) Re-labelling reproduces source: `test_relabel_reproduces_source`
  - Item 4 (e) Resume & incremental replay: `test_resume_and_incremental_replay`
  - Item 4 (f) Errors & resume: `test_agent_error_handling_and_resume`
  - Item 4 (g) FEN mismatch & missing shortlist: `test_corrupted_log_raises_value_error`
- [x] Contract §9 followed exactly. Any deviation goes in the report as a question; don't change the contract — all interfaces, output formats, interleaving order, and CLI flags conform to §9.
- [x] No change to game, gate behaviour, labeller or analysis code — verified; no files outside `replay/`, `prompts/`, and `tests/` were touched.
- [x] `bash scripts/check.sh` passes — verified; 601 passed, 1 skipped.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
102 files already formatted
== pytest ==
........................................................................ [ 11%]
........................................................................ [ 23%]
........................................................................ [ 35%]
........................................................................ [ 47%]
........................................................................ [ 59%]
........................................................................ [ 71%]
........................................................................ [ 83%]
........................................................................ [ 95%]
.........................                                                [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
601 passed, 1 skipped in 302.35s (0:05:02)
[check] PASS
```

## Deviations from spec
None.

## Questions for orchestrator
None.
