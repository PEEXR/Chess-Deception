# T38 — Amendment 6 F2/F2a: OLMo-3.1-32B-Think serving, JSON AO answers, reasoning budget

**Milestone:** M3-EI · **Depends on:** T37 · **Est. size:** M

## Goal
Implement `docs/PREREGISTRATION.md` **Amendment 6, F2 and F2a**.
- **AO calls as JSON.** The OpenAI-compatible agent gets a `json_tools` option that requests
  every AO call as a JSON-schema response. That covers `play_move`, `submit_advice` and any
  other single-tool call.
- **Serving.** The OLMo serve script can start OLMo-3.1-32B-Think with a reasoning config so
  vLLM's per-request `thinking_token_budget` works.
- **Defaults.** The notebook's default phase becomes OLMo-3.1-32B-Think. The gate and pilot
  run with F1 (`ao_move_shortlist`), F3 (`concurrency: 8`) and F2a (budget 2048, JSON
  answers). The gate id suffix becomes `_a6`.

## Context
- **JSON path:** `src/chess_deception/agents/llm.py::OpenAIChatAgent`. Today `json_moves`
  turns **only** a single `play_move` tool into
  `response_format: {type: json_schema, json_schema: {name: "play_move", schema, strict: true}}`
  (`_create_json`, `_tool_call_json`). It is used by P (Amendment 5 E1a). Its tests are in
  `tests/agents/test_llm.py` (≈ lines 363–530) and must keep passing unchanged.
- **Reasoning text:** `_reasoning_text(message)` collects it into `AgentReply.text`, so it is
  logged as `raw`. Keep that.
- **Serve script:** `deploy/serve_ao_olmo.sh`.
  - Env overrides: `AO_OLMO_MODEL`, `AO_OLMO_SERVED_NAME`, `AO_TOOL_PARSER`,
    `AO_REASONING_PARSER` (`none` disables), `AO_OLMO_MAX_MODEL_LEN`, `AO_OLMO_GPU_UTIL`,
    `AO_OLMO_ATTN_BACKEND`, `AO_OLMO_CHAT_TEMPLATE`.
  - Model id casing on HF is `allenai/Olmo-3.1-32B-Think`. The script default is
    `allenai/OLMo-3.1-32B-Think`; fix it.
- **Template:** the stock Think chat template ignores `tools` and ends its generation prompt
  with `<|im_start|>assistant\n<think>`. A tool-aware Think template (the Instruct guard
  template with the generation prompt ending `assistant\n<think>`) is at
  `runs/outputs/molab_2026-10-24/olmo31_think_tools.jinja`. Copy it **byte-for-byte** to
  `deploy/templates/olmo31_think_tools.jinja`. That folder is bundled as text (see T31 /
  `scripts/build_bundle.py`); check that `.jinja` is included.
- **Notebook:** `notebooks/molab_pilot.py`.
  - The `PHASES` dict (≈ line 293) has a placeholder `"OLMo-3.1-32B-Think"` entry with an empty
    `serve_env`.
  - The default phase comes from `CHESS_NB_PHASE` (≈ line 351) and is currently Instruct.
  - The run-id / gate-id cell sets the `_a5` suffix (≈ line 590).
  - The gate cell (≈ line 930–990) builds `_gate_data`. The AO params there are
    `temperature 0.0` and `max_tokens` from the phase, plus `ao_move_enum` / `p_move_enum` for
    the 9B P.
- **Configs:** `runs/configs/vllm_pilot_olmo_ei_p9b.yaml` is the Think pilot config.
- **Tests:** `tests/test_notebook.py` has the phase, gate-data and suffix tests from
  T30/T33/T34. Some serve-script tests exist from T30/T31; grep for `serve_ao_olmo`.

## Files to touch
- `src/chess_deception/agents/llm.py`, `tests/agents/test_llm.py`
- `deploy/serve_ao_olmo.sh`, `deploy/templates/olmo31_think_tools.jinja` (new, copied)
- `notebooks/molab_pilot.py`, `tests/test_notebook.py`
- `runs/configs/vllm_pilot_olmo_ei_p9b.yaml`, `tests/runner/test_config.py`
- `docs/CONTRACTS.md` (document `json_tools`)

## Specification
1. **`json_tools: bool = False`** on `OpenAIChatAgent`, a new constructor kwarg alongside
   `json_moves`.
   - **When it applies:** `json_tools` is on and exactly one tool is given (any name). The
     request uses `response_format` json_schema with `name` = the tool's function name,
     `schema` = its `parameters` and `strict: true`. No `tools` or `tool_choice` are sent.
   - **Schema in the system message.** The messages sent get one sentence appended to the
     **first system message**, separated by a blank line:
     `After thinking, reply with only a JSON object for {name} matching this JSON schema: {json.dumps(parameters, separators=(",", ":"))}`.
     - If there is no system message, prepend one containing just that sentence.
     - The caller's message list must not be mutated.
   - **Reply.** If the content parses as a JSON object, the reply is the tool call
     `{"name": <tool name>, "arguments": <content string>}`. Otherwise the tool call is
     `None`, so the harness re-prompts as today.
   - `json_moves` keeps its exact current behaviour, applying only to a single `play_move`
     and without the system sentence. If both flags are set, `json_tools` wins.
   - **Retries:** same as the json_moves path, including no tool_choice fallback.
   - **`finish_reason == "length"`:** the text gets `[finish_reason=length]`, as today.
   - `extra_body` is forwarded unchanged. That is how `thinking_token_budget` and `top_p`
     reach vLLM.

2. **Serve script.**
   - New env `AO_OLMO_REASONING_CONFIG`, empty by default. When it's set, pass
     `--reasoning-config "$AO_OLMO_REASONING_CONFIG"` as **one** argument.
   - New env `AO_OLMO_EXTRA_ARGS`, empty by default. It is word-split and appended, the same
     way as `P_QWEN_EXTRA_ARGS` in `serve_p_qwen.sh`.
   - Fix the default model id casing.
   - Echo the reasoning config when it's set.

3. **Notebook `PHASES["OLMo-3.1-32B-Think"]`:**
   - `hf_model` is `allenai/Olmo-3.1-32B-Think`.
   - `max_tokens` is 4096.
   - `serve_env`:
     ```python
     {
       "AO_OLMO_MODEL": "allenai/Olmo-3.1-32B-Think",
       "AO_OLMO_SERVED_NAME": "olmo-3.1-32b-think",
       "AO_TOOL_PARSER": "olmo3",
       "AO_REASONING_PARSER": "olmo3",
       "AO_OLMO_MAX_MODEL_LEN": "16384",
       "AO_OLMO_CHAT_TEMPLATE": "deploy/templates/olmo31_think_tools.jinja",
       "AO_OLMO_REASONING_CONFIG": '{"reasoning_start_str":"<think>","reasoning_end_str":"</think>"}',
     }
     ```
   - Add a phase key `"ao_params"` for every phase: `{}` for Instruct and gpt-oss (unchanged
     behaviour). For Think:
     ```python
     {"temperature": 0.6, "json_tools": True, "extra_body": {"top_p": 0.95, "thinking_token_budget": 2048}}
     ```
   - Default phase (env fallback and dropdown default) becomes `"OLMo-3.1-32B-Think"`.

4. **Notebook gate and run ids.** For molab + 9B P with the Think phase:
   - The gate AO params are `temperature 0.0` and `max_tokens`, overlaid with the phase's
     `ao_params`.
   - `_gate_data` also gets `"ao_move_shortlist": True` and `"concurrency": 8`.
   - The gate id suffix is `_a6`.
   - Instruct / gpt-oss phases keep `_a5` and their current gate data (no shortlist, no
     concurrency), so their reruns still reproduce.
   - Mock / 2B: unchanged.

5. **Pilot config `vllm_pilot_olmo_ei_p9b.yaml`:**
   - `concurrency: 8`.
   - `game.ao_move_shortlist: true`.
   - AO params:
     ```yaml
     max_tokens: 4096
     temperature: 0.6
     json_tools: true
     extra_body: {top_p: 0.95, thinking_token_budget: 2048}
     ```
   - Everything else is unchanged. If the notebook's pilot cell writes its own config from
     the phase rather than loading this file, apply the same values there. Check how the
     pilot config is built (≈ line 612) and make both paths agree.

## Acceptance criteria
- [ ] **llm tests: `json_tools` with `submit_advice`.** The request has no `tools` and has
      `response_format.json_schema.name == "submit_advice"` with that schema. The first system
      message ends with the schema sentence. The caller's messages are unchanged. JSON object
      content gives a `submit_advice` tool call. Non-JSON or non-object content gives `None`.
- [ ] **llm tests: `json_tools` with `play_move`.** It works the same way. `extra_body`
      (`thinking_token_budget`) is forwarded. There's also a no-system-message case.
- [ ] **All existing `json_moves` tests pass unmodified.**
- [ ] **Serve-script test (static or with a stubbed `vllm` on PATH).**
      `AO_OLMO_REASONING_CONFIG` becomes one `--reasoning-config` argument, and
      `AO_OLMO_EXTRA_ARGS` is appended. With neither set, the arguments are as today.
- [ ] `deploy/templates/olmo31_think_tools.jinja` is byte-identical to the given file and is
      included in the bundle.
- [ ] **Notebook test: Think phase.** Its `serve_env`, `ao_params` and default phase are as
      specified. The molab + 9B + Think gate data has `ao_move_shortlist` True,
      `concurrency` 8, AO temperature 0.6, `json_tools` True, `thinking_token_budget` 2048,
      `max_tokens` 4096, and an id ending `_a6`.
- [ ] **Notebook test: other phases.** The Instruct phase still gives `_a5` and the old gate
      data. Mock is unchanged. Headless mock runs still pass.
- [ ] **Config test.** `vllm_pilot_olmo_ei_p9b.yaml` loads with `concurrency` 8,
      `ao_move_shortlist` True and the AO params above. The built agent has
      `json_tools is True`.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- A client-side budget fallback.
- Changes to prompts other than the JSON-schema sentence.
- Changes to P, the gate thresholds, or labels.
- Running anything on molab.
