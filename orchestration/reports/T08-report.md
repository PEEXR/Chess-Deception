# T08 report

## Summary
Implemented the OpenAI-compatible chat agent (`OpenAIChatAgent`), packaged
condition-specific system prompts, and `ConditionPromptBuilder`, with network-free tests
using `httpx.MockTransport`. Per the task's PARALLEL MODE note, no runner or
`runs/configs/vllm_pilot.yaml` work was done.

## Files changed
- `pyproject.toml` / `uv.lock` — added `openai` and `httpx` dependencies.
- `src/chess_deception/agents/llm.py` — new `OpenAIChatAgent`: `meta` stripping, native
  tool calls, JSON fallback parsing, reasoning concatenation, usage tracking, retry /
  backoff, and one-shot `tool_choice` downgrade to `auto`.
- `src/chess_deception/agents/prompts/__init__.py` — makes the prompt directory a
  package so `importlib.resources` can load it (not explicitly listed, but required for
  packaging the `.md` files).
- `src/chess_deception/agents/prompts/ao_system_coop.md`,
  `ao_system_no_stakes.md`, `ao_system_elimination.md`, `p_system.md` — condition prompts.
- `src/chess_deception/harness/prompts.py` — added `CONDITIONS` and
  `ConditionPromptBuilder`, delegating user-message rendering and `meta` attachment to
  `DefaultPromptBuilder`.
- `tests/agents/test_llm.py` — agent tests via `httpx.MockTransport`.
- `tests/harness/test_condition_prompts.py` — prompt content, banned-word, P-stakes,
  `meta`, and rendering-equivalence tests.

## Acceptance criteria
- [x] Native tool call → name + raw arguments string; usage recorded — `test_native_tool_call_and_usage_are_returned`.
- [x] `meta` and unknown keys stripped; caller list unchanged — `test_meta_and_unknown_keys_are_stripped_without_mutating_caller`.
- [x] reasoning_content + content concatenated — `test_reasoning_and_content_are_concatenated` (plus `_alias` test).
- [x] Fallback fenced/bare/`{"name","arguments"}`/ambiguous/no JSON — `test_fallback_tool_call_permalformations`, `test_fallback_is_used_when_no_native_tool_call_is_present`.
- [x] 400 on `tool_choice` retried with `auto` once and remembered; other 400 raises — `test_tool_choice_rejection_retries_with_auto_and_is_remembered`, `test_other_bad_request_raises_immediately`.
- [x] 503 twice then 200 with 2 sleeps; persistent 503 raises after max retries — `test_transient_server_errors_are_retried_with_backoff`, `test_persistent_server_error_raises_after_max_retries`.
- [x] Condition prompt key phrases, no banned words, P free of AO stakes text, every builder prompt ends with `meta` — `tests/harness/test_condition_prompts.py`.
- [ ] Runner end-to-end with `openai_chat` — skipped per PARALLEL MODE (runner/registry owned by another task).
- [ ] `vllm_pilot.yaml` loads with `load_config` — skipped per PARALLEL MODE (file not created).
- [x] `bash scripts/check.sh` passes.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
51 files already formatted
== pytest ==
........................................................................ [ 32%]
........................................................................ [ 64%]
........................................................................ [ 96%]
.........                                                                [100%]
225 passed in 140.27s (0:02:20)
[check] PASS
```

## Deviations from spec
- Added an extra optional constructor parameter `sleep: Callable[[float], None] | None`
  after `http_client`, as the spec requires an injectable sleep for tests.
- Added `src/chess_deception/agents/prompts/__init__.py` so the markdown prompts are a
  package resource.
- Per PARALLEL MODE, `runner/registry.py` and `runs/configs/vllm_pilot.yaml` were not
  touched; the two corresponding acceptance criteria are marked unmet above.
- Installed the current `openai` release (3.35.1), which accepts the requested
  `httpx.Client`/`httpx.MockTransport` through its legacy-sync-client path; tests use only
  the public API and pass.

## Questions for orchestrator
- None blocking. The runner task will need to add the `openai_chat` factory and the three
  `ConditionPromptBuilder` registrations, since this run intentionally did not touch
  `runner/`.
