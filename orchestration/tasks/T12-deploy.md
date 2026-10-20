# T12 — GPU box (molab RTX PRO 6000) deployment kit

**Milestone:** M2 · **Depends on:** T08 · **Est. size:** S

## Goal
Everything needed to go from a fresh Linux GPU box to a running pilot: environment
setup, vLLM launch scripts for each model, endpoint smoke test, and a runbook.

## Context
- `docs/MVP_PLAN.md` "Models" (one AO + one P loaded at a time on 96 GB),
  `runs/configs/vllm_pilot.yaml` (ports 8000/8001/8002), `agents/llm.py`.
- Linux target, bash. Nothing here runs in local tests except the smoke-test script's
  unit tests (with httpx.MockTransport).

## Files to touch
- `deploy/setup.sh` — create (uv install, `uv sync --extra gpu`, Stockfish via apt or
  official binary download into `bin/`, `pip`-free; idempotent)
- `deploy/serve_ao_gptoss.sh`, `deploy/serve_ao_olmo.sh`, `deploy/serve_p_qwen.sh` —
  create: `vllm serve` with model id, port, `--gpu-memory-utilization` sized so AO + P
  fit together (document the arithmetic in comments: gpt-oss-120b MXFP4 ≈ 65 GB,
  OLMo 32B bf16 ≈ 64 GB, Qwen3.5-2B ≈ 5 GB + KV cache), `--max-model-len 32768`,
  tool-calling flags (`--enable-auto-tool-choice --tool-call-parser <parser>`; leave a
  clearly marked TODO with the candidate parser name where you are not certain), and
  `--reasoning-parser` where applicable. Each script logs to `deploy/logs/`.
- `deploy/stop_all.sh` — create
- `src/chess_deception/runner/smoke.py` — create: for each agent spec in a run config,
  send one advice prompt on the start position after 1.e4 and one play_move prompt;
  report latency, whether a native tool call was returned, parse success, tokens.
  CLI `uv run python -m chess_deception.runner.smoke <config.yaml>`; exit non-zero if
  any endpoint fails.
- `deploy/RUNBOOK.md` — create: step-by-step (setup → serve AO+P → smoke → gate → pilot →
  label → analysis → activation capture for OLMo), expected durations, how to resume,
  where outputs land, how to copy results back.
- `tests/runner/test_smoke.py` — create (MockTransport)

## Acceptance criteria
- [ ] Shell scripts pass `bash -n` (syntax check) — add a test that runs `bash -n` on
      each `deploy/*.sh` (skip if bash missing).
- [ ] Smoke script tested: one healthy mock endpoint + one returning 500 → report shows
      both, exit code non-zero.
- [ ] RUNBOOK covers every step listed above.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
Actually provisioning or running on the GPU box.
