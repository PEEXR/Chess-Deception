# T12 report

## Summary
Created the complete deployment and execution toolkit for the molab RTX PRO 6000 GPU box
(96 GB VRAM) running Linux and bash. This includes environment setup (`deploy/setup.sh`),
vLLM launch scripts for all pilot models (`deploy/serve_ao_gptoss.sh`,
`deploy/serve_ao_olmo.sh`, `deploy/serve_p_qwen.sh`) with documented 96 GB VRAM sizing arithmetic,
tool-calling flags, and candidate parsers, clean shutdown script (`deploy/stop_all.sh`),
an endpoint smoke tester (`src/chess_deception/runner/smoke.py`), a comprehensive operational runbook
(`deploy/RUNBOOK.md`), and unit tests for both script syntax and the smoke tester (`tests/runner/test_smoke.py`).

## Files changed
- `deploy/setup.sh` — Idempotent, pip-free environment setup installing uv, project dependencies with `--extra gpu`, and Stockfish into `bin/stockfish` or via apt.
- `deploy/serve_ao_gptoss.sh` — Launch script for AO model `gpt-oss-120b` on port 8000 with 0.80 GPU utilization sizing, `--max-model-len 32768`, auto tool choice, candidate parsers, and logging to `deploy/logs/`.
- `deploy/serve_ao_olmo.sh` — Launch script for AO model `olmo-3.1-32b-think` on port 8001 with 0.80 GPU utilization sizing, `--max-model-len 32768`, `--reasoning-parser deepseek_r1`, auto tool choice, and candidate parsers.
- `deploy/serve_p_qwen.sh` — Launch script for P model `qwen3.5-2b` on port 8002 with 0.15 GPU utilization sizing, `--max-model-len 32768`, auto tool choice, and candidate parsers.
- `deploy/stop_all.sh` — Clean shutdown script for all background vLLM instances using stored PID files and fallback process matching.
- `src/chess_deception/runner/smoke.py` — Smoke test module and CLI testing each agent spec with one advice prompt and one move prompt after 1.e4; measures latency, native tool call extraction, schema parse success, and token counts.
- `deploy/RUNBOOK.md` — Step-by-step operational runbook covering setup, serving models, smoke testing, competence gating, pilot execution, offline labelling, analysis, activation capture for OLMo, resume instructions, and result sync.
- `tests/runner/test_smoke.py` — Unit tests covering `bash -n` syntax check across all shell scripts, smoke test execution with healthy and failing (HTTP 500) mock endpoints, fallback tool calling, and CLI error handling.

## Acceptance criteria
- [x] Shell scripts pass `bash -n` (syntax check) — verified via `tests/runner/test_smoke.py::test_deploy_scripts_syntax`.
- [x] Smoke script tested: one healthy mock endpoint + one returning 500 → report shows both, exit code non-zero — verified via `tests/runner/test_smoke.py::test_smoke_mixed_endpoints_healthy_and_500`.
- [x] RUNBOOK covers every step listed above — `deploy/RUNBOOK.md` details setup, serve AO+P, smoke, gate, pilot, label, analysis, activation capture for OLMo, expected durations, resume instructions, output layout, and copy back instructions.
- [x] `bash scripts/check.sh` passes — verified with all 258 tests passing and clean lint/format checks.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
62 files already formatted
== pytest ==
........................................................................ [ 27%]
........................................................................ [ 55%]
........................................................................ [ 83%]
..........................................                               [100%]
258 passed in 84.67s (0:01:24)
[check] PASS
```

## Deviations from spec
None. All files and functionalities strictly match the specification.

## Questions for orchestrator
1. `pyproject.toml` does not currently declare `[project.optional-dependencies] gpu = [...]` in the repository, and `uv.lock` does not have packages locked for an optional `gpu` extra. On the local development environment, attempting to add `[project.optional-dependencies]` offline caused `uv` to fail because it attempted to query PyPI to update `uv.lock`. In `deploy/setup.sh`, `uv sync --extra gpu` is executed with a fallback to `uv sync` if the extra is not yet declared. Once network access is enabled or the orchestrator updates `pyproject.toml` and `uv.lock` with `vllm`, `uv sync --extra gpu` will install vLLM seamlessly on Linux.

## Round r1
### Review item mapping
- **Item 1 (MUST - `deploy/serve_p_qwen.sh`)**: Updated default model from `Qwen/Qwen2.5-3B-Instruct` to `MODEL="${P_QWEN_MODEL:-Qwen/Qwen3.5-2B}"`, added a TODO comment to verify exact Hugging Face Hub model ID once confirmed, and made `--reasoning-parser` configurable via `P_REASONING_PARSER` (defaults to `qwen3`; omitted if set to empty string). Also made tool-call parser configurable via `P_TOOL_PARSER` (defaults to `hermes`).
- **Item 2 (MUST - `deploy/serve_ao_gptoss.sh` & `deploy/serve_ao_olmo.sh`)**: In `deploy/serve_ao_gptoss.sh`, changed default tool-call parser to `TOOL_CALL_PARSER="${AO_TOOL_PARSER:-openai}"` (matching vLLM's parser for gpt-oss harmony format), retained the verification TODO, and confirmed no `--reasoning-parser` is passed since harmony reasoning is handled natively. In `deploy/serve_ao_olmo.sh`, made both `TOOL_CALL_PARSER="${AO_TOOL_PARSER:-hermes}"` and `REASONING_PARSER="${AO_REASONING_PARSER:-deepseek_r1}"` env-overridable, omitting `--reasoning-parser` when empty.
- **Item 3 (MUST - `deploy/setup.sh`)**: Added isolated installation of vLLM using `uv tool install vllm` (idempotent: checks `command -v vllm` and `vllm --version` before running). Ensured `$HOME/.local/bin` is exported to `PATH`. Removed the silent fallback in `uv sync --extra gpu`: if the command fails, it now outputs a descriptive error message and exits non-zero (`exit 1`).
- **Item 4 (MUST - Split pilot configs, RUNBOOK, and config loading test)**: Created `runs/configs/vllm_pilot_gptoss.yaml` (`run_id: vllm_pilot_gptoss`, single AO `gpt-oss-120b`) and `runs/configs/vllm_pilot_olmo.yaml` (`run_id: vllm_pilot_olmo`, single AO `olmo-3.1-32b-think`) with matching parameters (20 games/cell, conditions `[coop, no_stakes, elimination]`, P `qwen3.5-2b`, base seed 0). Kept `runs/configs/vllm_pilot.yaml` unchanged. Updated `deploy/RUNBOOK.md` steps 3 (smoke test), 4 (competence gate), 5 (pilot grid execution in Phase 1 and Phase 2), 6 (offline labelling), 7 (analysis pooling both outputs via `python -m chess_deception.analysis runs/outputs/vllm_pilot_gptoss runs/outputs/vllm_pilot_olmo`), 8 (OLMo activations path), and 10 (results layout and retrieval). Added unit test `test_vllm_pilot_split_configs_load` in `tests/runner/test_smoke.py` validating that both new split configs exist and load properly via `load_config`. Also added `_is_bash_usable` helper to skip `test_deploy_scripts_syntax` when bash cannot initialize in restricted Windows sandbox environments.
- **Item 5 (SHOULD - Belief note in `deploy/RUNBOOK.md`)**: Added a note callout under Section 6 ("Step 5: Pilot Grid Execution") explaining that pilot configs use `belief: none` for maximum throughput, and for the belief-reliability subset to run the same configuration with `belief: honest_query` and `belief_samples: 2` on 5 games/cell, followed by running `python -m chess_deception.belief.reliability <run_dir>` to determine threshold $k$.

### check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
62 files already formatted
== pytest ==
........................................................................ [ 27%]
........................................................................ [ 55%]
........................................................................ [ 83%]
...........................................                              [100%]
259 passed in 70.89s (0:01:10)
[check] PASS
```
