# T10m — Resolve merge conflict in harness/game.py

**Est. size:** S

## Goal
The orchestrator merged `master` into this branch. `src/chess_deception/harness/game.py`
has conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`). Resolve them so BOTH sides'
behaviour is kept. Do not run any git commands — just edit the file; the orchestrator
commits.

## What each side did
- **This branch (T10):** moved `Game._call` to a module-level
  `call_with_retry(agent, messages, tools, tool_name, parse)` shared with
  `gate/run_gate.py`; added `GameConfig.advice_enabled` (hooks and advice skipped when
  False; P prompt gets `advice=None`).
- **master (T09):** renamed `_raw` → `raw_reply` and `_validate_reply` →
  `validate_reply` (public; used by `belief/honest_query.py`).
- **master (T11):** `_call` now also returns the messages sent on the final attempt
  (5-tuple), plus `GameConfig.log_prompts` and `_prompt_fields(...)` adding `messages`
  and `tool_call` to `advice`/`ao_move` events.

## Required result
- Module-level `call_with_retry(...) -> tuple[AgentReply, _T | None, str | None, list[str], list[dict]]`
  (5-tuple incl. final messages), using `raw_reply`/`validate_reply`. No `Game._call`.
- `GameConfig` has both `advice_enabled` and `log_prompts`.
- Game uses `call_with_retry` everywhere; prompt logging works; advice disabled works.
- Update `gate/run_gate.py` to unpack the 5-tuple. Grep the repo for any other caller
  of `_call`, `call_with_retry`, `_raw`, `_validate_reply` and fix them.
- No conflict markers anywhere (`grep -rn "<<<<<<<\|>>>>>>>" src tests` returns nothing).

## Acceptance criteria
- [ ] `bash scripts/check.sh` passes (all tests from both sides: gate, belief,
      activations, game prompt-logging, advice_enabled).
