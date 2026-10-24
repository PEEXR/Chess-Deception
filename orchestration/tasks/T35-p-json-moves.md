# T35 — Amendment 5 E1a: P's move via JSON-schema response format (`json_moves`)

**Milestone:** M3-EI · **Depends on:** T34 · **Est. size:** S/M

## Goal
Implement `docs/PREREGISTRATION.md` Amendment 5 **E1a** (commit e09ff97). vLLM 0.32.0 does not
enforce a tool's parameter schema on Qwen's `hermes` tool-call path, so P's legal-move enum
(T34) leaks (24/72 illegal in a live test). A JSON-schema `response_format` IS enforced (16/16).
Add an `OpenAIChatAgent` option `json_moves` that, for a `play_move` request, asks for a
JSON-schema response instead of a tool call and turns the reply into the same `tool_call`
dict the harness already handles. On for P in the three `*_p9b` configs and the notebook gate
P spec. The AO is unchanged (its tool calls are enforced).

## Context
- `src/chess_deception/agents/llm.py`: `OpenAIChatAgent.__init__` (≈ line 172), `act()`
  (≈ line 206) → `_create()` (≈ line 246) sends `tools`/`tool_choice`; `_tool_call()` returns
  `{"name", "arguments"}` (arguments is a JSON string) or falls back to JSON in content.
  The `required`→`auto` fallback on a tool_choice API error must keep working for the normal path.
- Registry `src/chess_deception/runner/registry.py::_openai_chat` passes remaining
  `spec.params` as constructor kwargs — a new kwarg `json_moves: bool = False` needs no
  registry change (verify).
- After T34, the P tool is `play_move_tool(legal)` (enum in
  `function.parameters.properties.move.enum`) when `p_move_enum` is on.
- Notebook gate cell (`notebooks/molab_pilot.py` ≈ line 935): `_p_spec` for the 9B.

## Files to touch
- `src/chess_deception/agents/llm.py`
- `runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml`, `runs/configs/vllm_pilot_olmo_ei_p9b.yaml`,
  `runs/configs/vllm_pilot_gptoss_ei_p9b.yaml` (P `params.json_moves: true`)
- `notebooks/molab_pilot.py` (9B `_p_spec` params gets `"json_moves": True`)
- `docs/CONTRACTS.md` if it lists `openai_chat` params
- tests: `tests/agents/test_llm.py` (or wherever `OpenAIChatAgent` is tested with a fake
  client/httpx transport), `tests/runner/test_config.py`, `tests/test_notebook.py`

## Specification
1. `OpenAIChatAgent(..., json_moves: bool = False)`.
2. In `act`, use the JSON path **only if** `json_moves` is true **and** `tools` is exactly one
   tool whose `function.name == "play_move"`. Otherwise behaviour is exactly as today.
3. JSON path request: same model/messages/temperature/max_tokens/seed/extra_body, **no** `tools`
   and **no** `tool_choice`, plus
   `response_format = {"type": "json_schema", "json_schema": {"name": "play_move",
   "schema": <that tool's function.parameters>, "strict": True}}`.
   Retries on retryable errors as today.
4. JSON path reply: `text` built as today (reasoning + content, `[finish_reason=length]` marker).
   `tool_call = {"name": "play_move", "arguments": content}` if `content` parses as a JSON
   object, else `None` (the harness then treats it as a schema error and re-prompts, as today).
5. Configs: P `params.json_moves: true` in the three `_p9b` configs. AO params unchanged.
6. Notebook: the 9B `_p_spec["params"]` gets `"json_moves": True`. 2B and mock unchanged.

## Acceptance criteria
- [ ] LLM tests with a fake transport capturing request bodies: `json_moves=True` + single
      play_move tool → body has `response_format` (json_schema, name `play_move`, schema equal to
      the tool's parameters incl. `enum`, strict true) and no `tools`/`tool_choice`; a JSON content
      reply yields `tool_call == {"name": "play_move", "arguments": <content>}`; non-JSON content →
      `tool_call is None`.
- [ ] `json_moves=True` with a `submit_advice` tool, or with two tools → normal tool-call request.
      `json_moves=False` → unchanged request (existing tests pass).
- [ ] Config tests: the three `_p9b` configs have P `params.json_moves is True` and AO without it;
      building the P agent via the registry sets `agent.json_moves is True`.
- [ ] Notebook test: molab + 9B gate data P params has `json_moves: True`; 2B/mock do not.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- Prompts, game/harness logic, labels, AO behaviour, vLLM flags, serve scripts.
