# T23 — Seeds must fit int64; smoke test checks advice only for AO agents

**Milestone:** M3 · **Depends on:** T20 · **Est. size:** S

## Goal
Two bugs found live on molab (2026-10-23, vLLM 0.32.0):

1. **Blocker.** The competence gate crashed on its first request:
   `openai.BadRequestError: 400 … 'loc': 'body.seed', 'msg': 'Input should be less than or
   equal to 9223372036854775807', 'input': '9766507303852177993'`.
   `runner/run_grid.py::derive_seed` returns an *unsigned* 64-bit int
   (`int.from_bytes(digest[:8], "big")`), so ~half of all seeds exceed the signed int64
   range vLLM accepts. The same seeds flow into the pilot grid and belief runs.
2. `runner/smoke.py` sends the **advice** prompt to every agent, including protégé (P)
   agents that never give advice in the experiment, and reports them as FAIL.

## Files to touch
- `src/chess_deception/runner/run_grid.py` — `derive_seed`
- `src/chess_deception/agents/llm.py` — request seed
- `src/chess_deception/runner/smoke.py`
- tests: `tests/runner/test_run_grid.py` (or wherever `derive_seed` is tested),
  `tests/agents/` (llm agent tests), `tests/runner/test_smoke.py`

## Specification
1. `derive_seed(base_seed, key)` returns `int.from_bytes(digest[:8], "big") & (2**63 - 1)`
   (always in `[0, 2**63 - 1]`). Update the docstring ("Stable 63-bit non-negative seed …
   fits a signed int64"). Do not change `audit_sampler._stable_seed` (it only seeds a
   local `random.Random`).
2. In the OpenAI-compatible agent (`agents/llm.py`, `_create`), send
   `seed = self.seed & (2**63 - 1)` when `self.seed` is not None, else omit/None as today.
   Defensive: user-supplied config seeds may be large too.
3. Smoke test roles: an agent spec that appears in `config.ao_models` gets both the advice
   and the play_move check; a spec that appears **only** in `config.p_models` gets only
   the play_move check. `AgentCheckResult.advice_result` becomes `PromptCheckResult | None`
   (None = not applicable); `passed` ignores a None advice result; `format_report` prints
   `- advice     [SKIP] (protégé agent: advice not used)` for it. Add a `role` field
   (`"ao"`, `"p"` or `"ao+p"`) to `AgentCheckResult` and show it in the agent's report line.
4. No other behaviour changes.

## Acceptance criteria
- [ ] Test: `derive_seed` over ≥ 1000 different keys is always `0 <= s < 2**63`, and is
      deterministic (same inputs → same output).
- [ ] Test: an LLM agent constructed with `seed=2**64 - 1` sends a request whose `seed`
      is `< 2**63` (use the existing fake client / capture pattern in the llm tests).
- [ ] Test: `run_smoke` on a config whose P agent is a mock that would fail advice →
      P result has `advice_result is None`, `passed` True when its move check passes,
      report contains `[SKIP]`; an agent listed as AO still gets the advice check.
- [ ] Existing tests updated where they assumed unsigned seeds; full suite green.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- Notebook, deploy scripts, `paths.py` (a parallel task, T22, is editing those).
