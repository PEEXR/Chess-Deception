# T08b report

## Summary
Finished the runner wiring deferred from T08: registered the `openai_chat` agent factory
and the three condition prompt builders, added the move-cap rendering and truncated-reply
marker, created `runs/configs/vllm_pilot.yaml`, and added an end-to-end runner test against
an in-process fake OpenAI-compatible server. Also applied the T07 carry-over so
`results.jsonl` records `p_strikes` and `ao_strikes` separately.

## Files changed
- `src/chess_deception/runner/registry.py` — added `HTTP_CLIENT_FACTORY`, the
  `openai_chat` factory (model required, `base_url` from params or `OPENAI_BASE_URL`,
  runner seed forwarded), and `ConditionPromptBuilder` factories parameterised by
  `max_plies`. Unknown conditions now warn on stderr and fall back to
  `DefaultPromptBuilder`.
- `src/chess_deception/runner/run_grid.py` — passes `cfg.game.max_plies` to the prompt
  builder; result rows now carry `p_strikes` and `ao_strikes` instead of `strikes`;
  documented that errored games are intentionally retried on resume.
- `src/chess_deception/harness/prompts.py` — `ConditionPromptBuilder(condition,
  max_plies=120)` renders `{max_moves}` (= `max_plies // 2`) into the AO and P prompts.
- `src/chess_deception/agents/prompts/*.md` — added the `{max_moves}` move-cap sentence to
  all three AO prompts and `p_system.md`.
- `src/chess_deception/agents/llm.py` — appends `\n[finish_reason=length]` when the reply
  is truncated.
- `runs/configs/vllm_pilot.yaml` — 3 conditions × 2 AO × 1 P × 20 games, AO
  `max_tokens: 16384`, P `max_tokens: 2048`, `truth: stockfish`, `belief: none`.
- `tests/runner/test_llm_runner.py` — fake-server end-to-end test (1 game per condition,
  `max_plies: 10`), condition-prompt assertions, missing/env `base_url`, seed forwarding,
  and `vllm_pilot.yaml` loading.
- `tests/agents/test_llm.py` — truncation marker tests.
- `tests/harness/test_condition_prompts.py` — move-cap rendering tests.
- `tests/runner/test_run_grid.py` — expected result-row fields updated to
  `p_strikes`/`ao_strikes`.

## Acceptance criteria
- [x] Config with `openai_chat` AO/P on an `httpx.MockTransport` fake server runs 1 game
      per condition with `max_plies: 10`; advice events have `schema_error: false`; no
      `meta` keys reached the server — `test_llm_agents_run_every_condition_end_to_end`.
- [x] Fake server sees each condition's AO system prompt key phrase —
      `test_fake_server_sees_condition_specific_ao_prompts`.
- [x] `vllm_pilot.yaml` loads; missing `base_url` and no env gives a clear build-time
      `ValueError` — `test_vllm_pilot_config_loads`,
      `test_openai_chat_requires_base_url`.
- [x] `bash scripts/check.sh` passes.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
59 files already formatted
== pytest ==
........................................................................ [ 28%]
........................................................................ [ 56%]
........................................................................ [ 85%]
.....................................                                    [100%]
253 passed in 82.43s (0:01:22)
[check] PASS
```

## Deviations from spec
- Also modified three test files outside the listed "Files to touch"
  (`tests/agents/test_llm.py`, `tests/harness/test_condition_prompts.py`,
  `tests/runner/test_run_grid.py`). The first two are required by carry-over items 1–2
  ("add a test"); the third had to change because item 4 renamed the result column and the
  existing assertion hard-coded `strikes`.
- `build_prompt_builder` gained an optional `max_plies` argument (default 120) and now
  warns + falls back instead of raising for unknown conditions, per the spec.
- In `_openai_chat`, a `params.seed` would be overridden by the runner seed; `params.name`
  is ignored in favour of `AgentSpec.name`.

## Questions for orchestrator
None.
