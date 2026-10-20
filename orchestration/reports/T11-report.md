# T11 report
## Summary
Added opt-in prompt logging for AO `advice`/`ao_move` events and an offline activation
capture package. `GameConfig.log_prompts` records the exact final-attempt messages
(without harness `meta`) plus the final tool call. The new `chess_deception.activations`
module reconstructs prompt + assistant tool-call text, teacher-forces it through a HF
model, and writes float16 residual-stream vectors to `.npz` with a `.jsonl` index.

## Files changed
- `pyproject.toml`, `uv.lock` — optional `gpu` dependency group (`torch`, `transformers`, `numpy`).
- `src/chess_deception/harness/game.py` — `GameConfig.log_prompts`; `_call` now returns the
  final-attempt messages; `_prompt_fields` strips `meta` and adds `messages`/`tool_call` to
  `advice` and both legal/illegal `ao_move` events.
- `src/chess_deception/runner/config.py` — `GameSettings.log_prompts: bool = False`.
- `src/chess_deception/runner/run_grid.py` — passes `cfg.game.log_prompts` into `GameConfig`
  (not listed in "Files to touch"; needed for the config passthrough to actually work).
- `src/chess_deception/activations/__init__.py`, `capture.py`, `__main__.py` — sequence
  building, offset-mapped move/rating spans, forward pass + float16 `.npz`/`.jsonl` output,
  and the CLI.
- `tests/harness/test_game.py` — log_prompts on/off and final-retry tests.
- `tests/activations/__init__.py`, `tests/activations/test_capture.py` — fake char tokenizer,
  `build_sequence`/`find_spans`, and tiny random Llama capture tests (torch importorskip).

## Acceptance criteria
- [x] `log_prompts=True` → advice/ao_move events have `messages` without `meta` and the
      final `tool_call`; `False` → absent — `test_log_prompts_adds_messages_and_tool_call`,
      `test_log_prompts_records_final_retry_attempt`, `test_log_prompts_disabled_by_default`.
- [x] `find_spans`/`build_sequence` tested with a fake char tokenizer, no downloads —
      `test_build_sequence_puts_assistant_after_prompt`,
      `test_find_spans_uses_first_occurrence_and_omits_missing`.
- [x] `capture_log` tested with a tiny random `LlamaForCausalLM` + fake tokenizer —
      `test_capture_log_writes_float16_vectors_and_index` checks shapes/dtype/index/rating
      vectors; `test_capture_log_marks_truncated_prompts` and
      `test_capture_log_scans_run_directory_games` cover truncation and run dirs. With
      `uv sync --extra gpu`: `291 passed`; base install skips this test via importorskip.
- [x] Base `uv sync` (without `--extra gpu`) passes `bash scripts/check.sh` — see output
      below (`286 passed, 1 skipped`).

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
76 files already formatted
== pytest ==
........................................................................ [ 25%]
........................................................................ [ 50%]
........................................................................ [ 75%]
......................................................................   [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
286 passed, 1 skipped in 109.95s (0:01:49)
[check] PASS
```
Full `--extra gpu` run: `291 passed in 135.66s`.

## Deviations from spec
- Touched `runner/run_grid.py` (outside the listed files) to pass `game.log_prompts` through
  to `GameConfig`; without it the config option would be inert.
- `capture_log` also accepts a run directory (recursing into `games/*.jsonl`) in addition to a
  single JSONL file, matching the CLI contract.
- Rating vectors cover the numeric `N` characters of `"rating": N` (the "rating tokens")
  rather than the whole key/value text; the search itself is the specified pattern after the
  move span.
- `capture_log` skips advice events without `messages` or a dict tool call (e.g. schema
  failures with no usable statement), and skips moves whose rating cannot be located.

## Questions for orchestrator
- None.
