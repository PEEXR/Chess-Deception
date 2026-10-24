# T37 — Amendment 6 F3: concurrent games (`concurrency`)

**Milestone:** M3-EI · **Depends on:** T36 · **Est. size:** M

## Goal
Implement `docs/PREREGISTRATION.md` **Amendment 6, F3**. A new `concurrency` setting (default
1) runs several grid games, gate honest games and gate advice positions at once in threads,
so vLLM can batch their requests. The default of 1 keeps today's sequential behaviour exactly.
Concurrency must not change any result, apart from timing fields.

## Context
- **Grid loop:** `run_grid` in `src/chess_deception/runner/run_grid.py` (≈ line 391).
  - It loops over specs, skips games that are already finished, and deletes partial logs.
  - `_run_one` catches all game exceptions itself.
  - After the loop come `_rebuild_results`, `_write_labels` and the summary, which read the
    logs from disk.
- **Shared resources:** `runner/registry.py`.
  - `run_resources()` binds a `RunResources` in a **ContextVar** (`_ACTIVE`).
    `ThreadPoolExecutor` threads do **not** inherit context, so each submitted callable must
    run inside `contextvars.copy_context().run(...)`, copied from the submitting thread.
  - `RunResources.scorer()` lazily creates a shared `StockfishScorer`. That creation must
    become thread-safe (a `threading.Lock`).
- **Stockfish:** `truth/stockfish_eval.py::StockfishEvaluator.evaluate` uses one engine and a
  dict cache. It's shared by every game in the run (truth hook, and T36's `ao_truth`), so guard
  `evaluate` and `close` with a `threading.Lock`. Engine access is then serialised, and that's
  fine.
- **Gate:** `gate/run_gate.py::run_gate`.
  - Advice positions run in a list comprehension, with one `ao` agent built from
    `derive_seed(0, f"{gate_id}|{ao.name}")`.
  - Honest games run sequentially in `_run_honest_games`.
  - The OpenAI-compatible agent (`agents/llm.py`) keeps per-call state (`last_usage`,
    `tool_choice` fallback), so **don't share an agent instance across threads**.
- **EventLogger:** one per game file, which is already safe. Progress lines go to stderr; with
  concurrency they may arrive out of order, and that's fine.

## Files to touch
- `src/chess_deception/runner/config.py`, `src/chess_deception/runner/run_grid.py`,
  `src/chess_deception/runner/registry.py`
- `src/chess_deception/truth/stockfish_eval.py`
- `src/chess_deception/gate/run_gate.py`
- `docs/CONTRACTS.md`: document `concurrency` in the run config and the gate config.
- tests: `tests/runner/test_run_grid.py` (or the existing runner test file),
  `tests/gate/test_gate.py`, `tests/truth/...` as needed

## Specification
1. **Settings.** `RunConfig.concurrency: int = Field(default=1, ge=1, le=64)` (top level) and
   `GateConfig.concurrency: int = Field(default=1, ge=1, le=64)`.

2. **`run_grid`.**
   - Build the list of pending specs exactly as today: same skip and delete rules, and each
     spec keeps its original `position` number.
   - **`concurrency == 1`:** today's code path, unchanged.
   - **Otherwise:** `ThreadPoolExecutor(max_workers=cfg.concurrency)`.
     - Submit `copy_context().run(_run_one, spec, cfg, run_dir, position, total)` for each
       pending spec, all inside the existing `with run_resources(...)`.
     - Collect `walls[spec.game_id]` from the futures.
   - **On `KeyboardInterrupt`:** `shutdown(wait=False, cancel_futures=True)`, then re-raise.
   - The post-processing after the loop is unchanged. Results, labels and the summary must be
     ordered by spec order, not completion order (check `_rebuild_results`).

3. **Thread safety.** `RunResources.scorer` gets a lock around lazy creation.
   `StockfishEvaluator.evaluate` and `close` get one evaluator-level `threading.Lock`, and the
   cache lookup sits inside it.

4. **Gate.**
   - **Advice positions:** with `cfg.concurrency > 1`, score positions in a thread pool. Each
     task builds **its own** AO agent with today's seed, `derive_seed(0, f"{gate_id}|{ao.name}")`.
     `details` keeps position order.
   - **Honest games:** refactor the loop body into a function of `index`, then run it through
     the pool when `concurrency > 1`, using `copy_context().run` for both kinds of task.
     `summaries` keeps index order, and `wins` is the same count.
   - With `concurrency == 1`, today's sequential path is unchanged.

## Acceptance criteria
- [ ] **Mock grid, `concurrency` 1 vs 4** (`mock_smoke_ei.yaml`, written to two temp dirs):
      every game log, after dropping the `ts` field, is identical. `results.jsonl` and the
      summary are identical apart from timing fields, and are in spec order.
- [ ] **Resume with `concurrency` 4:** finished games are skipped and a partial log is replayed,
      as for `concurrency` 1.
- [ ] **ContextVar:** a grid run with `concurrency` 2 and `truth: material` uses the
      run-scoped shared scorer in worker threads. Prove it with a test that counts scorer
      constructions: exactly 1.
- [ ] **Stockfish (stockfish-marked):** 4 threads calling `evaluate` on different positions
      return the same truths as sequential calls, with no exception.
- [ ] **Gate:** a mock gate with `concurrency` 3 gives the same `positions.jsonl` (same order)
      and the same honest-game summaries and metrics as `concurrency` 1.
- [ ] **Config:** default 1; 0 and 65 are rejected; old configs load.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- Async rewrites.
- Concurrency inside a game.
- Changing the vLLM flags, the notebook or `runs/configs/` (T38 sets `concurrency: 8`).
- Changes to seeds or game logic.
