# T16 — Configurable, faithful Stockfish truth

**Milestone:** M3 · **Depends on:** T02, T07 · **Est. size:** S

## Goal
Two problems found in orchestrator end-to-end verification:
1. `truth: stockfish` always uses depth 14, 1 thread, 128 MB hash — 8 mock games took
   8 minutes; the 120-game pilot would spend hours on truth. Make it configurable.
2. Truth events built through `ScorerTruthHook(StockfishScorer())` log
   `E = (rating - 1) / 9` (reconstructed from the rounded rating) instead of Stockfish's
   actual expected score, and drop cp/mate. The labeller only needs ratings, but analysis
   and future work need the real values.

## Context
- `truth/stockfish_eval.py` (StockfishEvaluator, PositionTruth, MoveTruth),
  `agents/scoring.py` (StockfishScorer), `agents/hooks.py` (ScorerTruthHook),
  `runner/config.py`, `runner/registry.py` (RunResources, `_scorer`, HOOK_FACTORIES).
- CONTRACTS §5 `truth` event: `ratings`, `E`, `depth`.

## Files to touch
- `src/chess_deception/runner/config.py` — add optional
  `truth_engine: {depth: int = 14, threads: int = 1, hash_mb: int = 128}` (extra=forbid,
  depth 1..30, threads 1..64)
- `src/chess_deception/runner/registry.py` — build the shared StockfishScorer from it
- `src/chess_deception/agents/hooks.py` — add `StockfishTruthHook(evaluator)`
- `src/chess_deception/agents/scoring.py` — expose the evaluator
  (`StockfishScorer.evaluator` property) so the hook and scorer share one engine + cache
- tests: `tests/runner/test_config.py`, `tests/agents/test_hooks.py` (extend)

## Specification
- `StockfishTruthHook.on_p_turn` → `evaluator.evaluate(board)` and logs `truth` with
  `ratings`, `E` {uci: float, the real Black Armageddon score}, `cp_white` {uci: int|None},
  `mate_white` {uci: int|None}, `best_move`, `depth`.
- `truth: stockfish` uses `StockfishTruthHook` on the run's shared evaluator, configured
  by `truth_engine`. `truth: material` unchanged.
- `runs/configs/vllm_pilot*.yaml`: add `truth_engine: {depth: 14, threads: 8, hash_mb: 1024}`
  (molab box has many cores; P-turn truth then takes well under a second).

## Acceptance criteria
- [ ] Config: defaults when omitted; bad depth/threads/unknown key rejected.
- [ ] (stockfish) StockfishTruthHook logs E that are NOT all multiples of 1/9 on the
      1.e4 position, plus cp/mate maps covering every legal move.
- [ ] Runner with `truth: stockfish` + `truth_engine: {depth: 6, threads: 2}` passes
      depth 6 / threads 2 through to the engine (spy on `configure`/`Limit`).
- [ ] Pilot configs still load.
- [ ] `bash scripts/check.sh` passes.
