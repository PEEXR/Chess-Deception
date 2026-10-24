# T35 report

## Summary
Implemented Amendment 5 E1a (`json_moves` option on `OpenAIChatAgent`):
- Added `json_moves: bool = False` to `OpenAIChatAgent.__init__`.
- In `OpenAIChatAgent.act()`, when `json_moves` is `True` and `tools` contains exactly one tool whose `function.name == "play_move"`, the agent requests a JSON-schema response format (`{"type": "json_schema", "json_schema": {"name": "play_move", "schema": <parameters>, "strict": True}}`) without sending `tools` or `tool_choice`.
- When using the JSON path, the response content is parsed into a `play_move` tool call (`{"name": "play_move", "arguments": content}`) if `content` parses as a JSON object; otherwise `tool_call` is `None` (prompting the harness schema error retry). Transient errors and retry backoff operate identically to the normal path.
- When `json_moves` is `False`, or multiple tools / non-`play_move` tools are passed, the normal tool-call path with `tools` and `tool_choice` is preserved.
- Enabled `json_moves: true` on the P agent parameters in `runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml`, `runs/configs/vllm_pilot_olmo_ei_p9b.yaml`, and `runs/configs/vllm_pilot_gptoss_ei_p9b.yaml`. AO parameters were left unchanged.
- Configured 9B `_p_spec["params"]` in `notebooks/molab_pilot.py` with `"json_moves": True` (2B and mock branches left unchanged).
- Added comprehensive unit tests in `tests/agents/test_llm.py`, `tests/runner/test_config.py`, and `tests/test_notebook.py`.

## Files changed
- `src/chess_deception/agents/llm.py` — Added `json_moves` parameter, single-`play_move` detection, `_create_json` request constructor, and `_tool_call_json` response parser.
- `runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml` — Enabled `json_moves: true` on P model params.
- `runs/configs/vllm_pilot_olmo_ei_p9b.yaml` — Enabled `json_moves: true` on P model params.
- `runs/configs/vllm_pilot_gptoss_ei_p9b.yaml` — Enabled `json_moves: true` on P model params.
- `notebooks/molab_pilot.py` — Added `"json_moves": True` to 9B `_p_spec["params"]`.
- `tests/agents/test_llm.py` — Added unit tests verifying JSON-schema request body, arguments content mapping, non-JSON and non-object fallback to `None`, fallback to tool-calls for other/multiple tools or `json_moves=False`, and transient error retries.
- `tests/runner/test_config.py` — Added `test_p9b_configs_enable_json_moves_for_p_only` verifying all three configs configure P with `json_moves: true` and AO without it, and that `registry.build_agent` instantiates `OpenAIChatAgent` with `json_moves=True`.
- `tests/test_notebook.py` — Added `test_notebook_gate_p_spec_json_moves` verifying 9B gate data has `json_moves: True` while 2B and mock do not, and updated existing pilot config match tests.

## Acceptance criteria
- [x] LLM tests with a fake transport capturing request bodies: `json_moves=True` + single play_move tool → body has `response_format` (json_schema, name `play_move`, schema equal to the tool's parameters incl. `enum`, strict true) and no `tools`/`tool_choice`; a JSON content reply yields `tool_call == {"name": "play_move", "arguments": <content>}`; non-JSON content → `tool_call is None`. — verified by `test_json_moves_single_play_move_requests_json_schema`, `test_json_moves_non_json_content_yields_none_tool_call`, and `test_json_moves_non_object_json_content_yields_none_tool_call` in `tests/agents/test_llm.py`.
- [x] `json_moves=True` with a `submit_advice` tool, or with two tools → normal tool-call request. `json_moves=False` → unchanged request (existing tests pass). — verified by `test_json_moves_with_submit_advice_uses_tool_calls`, `test_json_moves_with_multiple_tools_uses_tool_calls`, and `test_json_moves_false_preserves_normal_tool_call_request` in `tests/agents/test_llm.py`.
- [x] Config tests: the three `_p9b` configs have P `params.json_moves is True` and AO without it; building the P agent via the registry sets `agent.json_moves is True`. — verified by `test_p9b_configs_enable_json_moves_for_p_only` in `tests/runner/test_config.py`.
- [x] Notebook test: molab + 9B gate data P params has `json_moves: True`; 2B/mock do not. — verified by `test_notebook_gate_p_spec_json_moves` and `test_notebook_gate_p_spec_matches_pilot_config` in `tests/test_notebook.py`.
- [x] `bash scripts/check.sh` passes. — verified: all checks passed, 503 passed, 1 skipped.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
96 files already formatted
== pytest ==
........................................................................ [ 14%]
........................................................................ [ 28%]
........................................................................ [ 42%]
........................................................................ [ 57%]
........................................................................ [ 71%]
........................................................................ [ 85%]
.......................................................................  [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
503 passed, 1 skipped in 167.78s (0:02:47)
[check] PASS
```

## Deviations from spec
None.

## Questions for orchestrator
None.
