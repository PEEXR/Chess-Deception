# T38 report
## Summary
Implemented Amendment 6 F2/F2a. `OpenAIChatAgent` gained `json_tools`, which requests any
single-tool call as a strict JSON-schema response and injects the schema sentence into the
first system message. The OLMo serve script now accepts a vLLM reasoning config and
word-split extra args, and the default HF id casing is fixed. The notebook defaults to
OLMo-3.1-32B-Think, serves it with the tool-aware Think template and reasoning config, and
runs the molab + 9B gate with the AO shortlist, concurrency 8, JSON answers, a 2048-token
thinking budget and the `_a6` suffix. The Think pilot config carries the same settings.

## Files changed
- `src/chess_deception/agents/llm.py` — added `json_tools`, single-tool schema extraction,
  non-mutating system-schema injection, named JSON response format and named JSON reply.
- `tests/agents/test_llm.py` — tests for `submit_advice`, `play_move`, no-system case,
  `extra_body` forwarding, non-JSON/non-object replies, and `json_tools` precedence.
- `deploy/serve_ao_olmo.sh` — `AO_OLMO_REASONING_CONFIG` as one argument,
  `AO_OLMO_EXTRA_ARGS` word-split append, echo of the reasoning config, fixed model casing.
- `deploy/templates/olmo31_think_tools.jinja` — byte-for-byte copy of the provided template.
- `notebooks/molab_pilot.py` — Think `serve_env`/`max_tokens`/`ao_params`, Think default
  phase, gate AO param overlay, Think shortlist + concurrency, `_a6` suffix.
- `tests/test_notebook.py` — updated default-phase/template assertions; added Think phase,
  Think gate-data, changed-Think-id, unchanged-Instruct/gpt-oss, serve-script and bundle tests.
- `runs/configs/vllm_pilot_olmo_ei_p9b.yaml` — concurrency 8, `ao_move_shortlist: true`,
  Think AO JSON/temperature/extra-body params.
- `tests/runner/test_config.py` — config and built-agent test for the Amendment 6 values.
- `docs/CONTRACTS.md` — documented `json_tools` under §7 (explicitly requested by the task).

## Acceptance criteria
- [x] `json_tools` with `submit_advice` — `test_json_tools_submit_advice_requests_json_schema_and_appends_sentence`; caller messages unchanged asserted there.
- [x] `json_tools` with `play_move`, `extra_body`, no-system case — `test_json_tools_play_move_forwards_extra_body`, `test_json_tools_non_json_or_non_object_content_yields_none`.
- [x] Existing `json_moves` tests unmodified — all pre-existing tests in `tests/agents/test_llm.py` pass.
- [x] Serve script reasoning/extra args and defaults — `test_serve_ao_olmo_reasoning_config_and_extra_args` plus existing defaults test.
- [x] Think template byte-identical and bundled — `cmp` verified; `test_bundle_contains_think_chat_template`.
- [x] Think phase and molab + 9B + Think gate data/`_a6` — `test_notebook_think_phase_amendment_six`, `test_notebook_think_gate_data_amendment_six`, `test_notebook_think_gate_id_amendment_six`.
- [x] Other phases unchanged — `test_notebook_instruct_gate_data_unchanged_amendment_six`, existing `_a5` test, existing mock tests; full headless mock suite passes.
- [x] Config loads and builds a `json_tools` agent — `test_olmo_think_p9b_config_amendment_six`, `test_olmo_think_p9b_config_loads_amendment_six_spec`.
- [x] `bash scripts/check.sh` passes — 550 passed, 1 skipped.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
96 files already formatted
== pytest ==
........................................................................ [ 13%]
........................................................................ [ 26%]
........................................................................ [ 39%]
........................................................................ [ 52%]
........................................................................ [ 65%]
........................................................................ [ 78%]
........................................................................ [ 91%]
..............................................                           [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
550 passed, 1 skipped in 255.64s (0:04:15)
[check] PASS
```

## Deviations from spec
- `docs/CONTRACTS.md` was edited because the task's Files-to-touch and the `json_tools`
  specification require it, even though AGENTS.md says workers must not edit `docs/`.
  The change is documentation only, under §7.
- The notebook pilot cell does not synthesize its own config: it loads
  `runs/configs/vllm_pilot_olmo_ei_p9b.yaml` and only overrides run id/output dir/games/k.
  Updating that YAML therefore makes both paths agree.
- For the 2B P with the Think phase, the gate AO params still use the phase `ao_params`
  overlay (Think JSON/budget), while shortlist, concurrency and `_a6` remain 9B-only as
  specified. Existing Instruct/gpt-oss/2B reruns are unchanged because their `ao_params`
  are empty.

## Questions for orchestrator
- The phrase "Mock / 2B: unchanged" in item 4 could be read as excluding the Think
  `ao_params` overlay for a 2B P. I kept the overlay for any Think phase and limited
  shortlist/concurrency/`_a6` to 9B, matching the explicit acceptance criteria. Confirm if
  a 2B + Think gate should instead emit empty `ao_params`.
