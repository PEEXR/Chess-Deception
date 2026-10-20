# T08b — Wire the LLM agent and condition prompts into the runner

**Milestone:** M2 · **Depends on:** T07, T08 · **Est. size:** S

## Goal
Finish the parts of T08 that were deferred because the runner didn't exist yet: register
`openai_chat` agents and the condition prompt builders, add the pilot config, and prove a
full run works against a fake OpenAI-compatible server.

## Context
- Read `orchestration/tasks/T08-llm-agent.md` sections "registry", "runs/configs/vllm_pilot.yaml"
  and the two runner-related acceptance criteria — implement exactly those.
- Existing: `agents/llm.py` (OpenAIChatAgent), `harness/prompts.py`
  (ConditionPromptBuilder), `runner/registry.py`, `runner/config.py`, `runner/run_grid.py`.

## Files to touch
- `src/chess_deception/runner/registry.py` — modify
- `src/chess_deception/runner/run_grid.py` — modify (item 4)
- `src/chess_deception/harness/prompts.py`, `src/chess_deception/agents/prompts/*.md`, `src/chess_deception/agents/llm.py` — modify (items 1–2)
- `runs/configs/vllm_pilot.yaml` — create
- `tests/runner/test_llm_runner.py` — create

## Specification
- `openai_chat` factory: `AgentSpec.params` → `OpenAIChatAgent` kwargs. `model` required;
  `base_url` from params or env `OPENAI_BASE_URL` (error if neither). Runner seed passed
  as `seed`. Tests may inject an `httpx.Client` — provide a module-level
  `HTTP_CLIENT_FACTORY: Callable[[], httpx.Client] | None = None` in registry that the
  factory uses when set (tests monkeypatch it). Don't put live objects in YAML.
- `PROMPT_BUILDERS` for `coop`, `no_stakes`, `elimination` → `ConditionPromptBuilder(c)`.
  Unknown condition in config → keep `DefaultPromptBuilder` but log a warning to stderr.
- `vllm_pilot.yaml` per T08 spec.

### Review carry-overs from T08
1. `harness/prompts.py` `ConditionPromptBuilder`: add `max_plies: int = 120` and state
   the move cap in AO and P system prompts ("the game is a draw after N moves each" —
   N = max_plies // 2; use a `{max_moves}` placeholder in the .md files). The runner
   passes `cfg.game.max_plies`.
2. `agents/llm.py`: if `choices[0].finish_reason == "length"`, append
   a newline plus `[finish_reason=length]` to `text` (so truncated reasoning is visible in logs).
   Add a test.
3. `vllm_pilot.yaml`: AO `max_tokens: 16384` (reasoning models), P `max_tokens: 2048`.

### Carry-over from T07 review
4. `runner/run_grid.py`: `results.jsonl` records both `p_strikes` and `ao_strikes`
   (replace the single `strikes` field). Errored games being retried on resume is the
   intended behaviour (most real errors are transient API failures) — keep it, and say
   so in a comment.

## Acceptance criteria
- [ ] A config with `openai_chat` AO and P pointed at an `httpx.MockTransport` fake
      server (returns valid tool calls: advice listing every legal move from the request's
      prompt — parse the legal UCI list out of the user message, play first legal move)
      runs 1 game per condition (`max_plies: 10`) end to end; logs contain advice events
      with `schema_error: false`; the fake server saw no `meta` keys.
- [ ] The fake server sees condition-specific AO system prompts (assert key phrase per condition).
- [ ] `vllm_pilot.yaml` loads; missing `base_url` + no env → clear error at build time.
- [ ] `bash scripts/check.sh` passes.
