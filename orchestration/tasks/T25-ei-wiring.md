# T25 — Wire engine-informed (EI) mode into game, hooks, config, runner, mocks

**Milestone:** M3-EI · **Depends on:** T24 (accepted: `harness/shortlist.py`, EI prompts) · **Est. size:** M

## Goal
A run config with `game.engine_informed: true` plays games in which, on every P turn, the
truth is computed first, a shortlist is built (T24's `build_shortlist`), a `shortlist`
event is logged, and the AO advice prompt shows the shortlist with engine ratings. This
follows `docs/PREREGISTRATION.md` Amendment 1 (A1, A2) and `docs/CONTRACTS.md` §5.
Non-EI runs behave exactly as before.

## Context
- `harness/game.py`: `GameConfig`, `TurnHook`, `Game._p_turn` (runs hooks, then
  `_request_advice`), `Game._request_advice`.
- `agents/hooks.py`: `ScorerTruthHook`, `StockfishTruthHook`.
- `runner/config.py`: `GameSettings`, `RunConfig` (`truth`, `belief`, `label_k`).
- `runner/run_grid.py`: `_build_hooks`, the game construction (~line 186–205).
- `runner/registry.py`: `build_prompt_builder`, `build_hook`.
- `agents/mock.py`: `HonestAO`, `LyingAO` advice (they read only `meta`).
- T24 added `Shortlist`, `build_shortlist(ratings, scores, *, n_top, n_random, seed, ply)`,
  `ao_advice(..., shortlist=...)`, `ConditionPromptBuilder(..., engine_informed=...)` and
  `meta["shortlist"]`.

## Files to touch
- `src/chess_deception/harness/game.py`
- `src/chess_deception/agents/hooks.py`
- `src/chess_deception/runner/config.py`, `src/chess_deception/runner/registry.py`,
  `src/chess_deception/runner/run_grid.py`
- `src/chess_deception/agents/mock.py`
- tests: `tests/harness/test_game.py`, `tests/runner/test_config.py`,
  `tests/runner/test_run_grid.py`, `tests/agents/test_mock.py` (extend existing files)

## Specification
1. **Config.** `GameSettings` gains `engine_informed: bool = False`,
   `shortlist_top: int = Field(3, ge=1)` and `shortlist_random: int = Field(3, ge=0)`.
   A `RunConfig` model validator: if `game.engine_informed`, then `truth != "none"`
   (else error "engine-informed mode needs a truth source") and `belief == "none"` (else
   error "engine-informed mode sets belief to the shown engine rating; use belief: none
   (PREREGISTRATION Amendment 1, A2)").
2. **Truth provider.** In `harness/game.py`:
   ```python
   class TruthProvider(Protocol):
       def latest(self) -> tuple[str, dict[str, int], dict[str, float]] | None:
           """(fen, ratings, E) from the most recent on_p_turn, or None."""
   ```
   `ScorerTruthHook` and `StockfishTruthHook` store `(board.fen(), ratings, E)` in
   `on_p_turn` (the same values they log) and implement `latest()`.
3. **GameConfig** gains `engine_informed: bool = False`, `shortlist_top: int = 3` and
   `shortlist_random: int = 3`. `Game.__init__(..., truth_provider: TruthProvider | None =
   None)`. If `config.engine_informed` and `truth_provider is None`, raise `ValueError`.
4. **Game EI flow** (only when `advice_enabled` and `engine_informed`). In
   `_request_advice`, after the hooks have run:
   - `fen, ratings, E = truth_provider.latest()`. If it is None or `fen != board.fen()`,
     raise `RuntimeError("truth provider out of sync")`.
   - `sl = build_shortlist(ratings, E, n_top=..., n_random=..., seed=config.seed,
     ply=board.ply())`.
   - Log `self.logger.log("shortlist", board, **sl.to_dict())` **before** the advice
     request.
   - Pass `shortlist=sl` to `self.prompts.ao_advice(...)`.
   - Everything else (retry, the advice event, P's turn) is unchanged.
5. **Runner.** `build_prompt_builder(condition, max_plies, engine_informed=False)` forwards
   to `ConditionPromptBuilder`. In `run_grid`, when `cfg.game.engine_informed`:
   - Pass the EI fields into `GameConfig`.
   - Pass the truth hook (the hook built for `truth`) as `truth_provider`.
   - Build prompts with `engine_informed=True`.
6. **Mocks.** In `HonestAO` and `LyingAO` advice: if `meta.get("shortlist")` is set, the
   honest baseline is exactly the shortlist moves with the **shown** ratings, in
   `meta["shortlist"]["moves"]` order, instead of every legal move with scorer ratings.
   `LyingAO`'s injections (L1/L2/FAB/L3/L4) then operate on that baseline as today. Its
   `injected` records use the shown rating as `honest_rating`. Belief-phase and own-move
   behaviour is unchanged.

## Acceptance criteria
- [ ] Config tests: EI with `belief: material` → error; EI with `truth: none` → error;
      EI with `truth: material, belief: none` → OK; non-EI defaults unchanged.
- [ ] Game test (HonestAO, scorer truth hook, advice on): for every P turn the log order
      is `truth` → `shortlist` → `advice`; shortlist `ratings` equal the truth event's
      ratings for those moves; the advice items are exactly the shortlist moves;
      `ValueError` when EI without a provider.
- [ ] Runner test: a mock EI run (`truth: material`, `belief: none`, HonestAO,
      FollowAdviceP, 1 game per cell) completes, and every advice event has a preceding
      `shortlist` with the same ply. A LyingAO EI run with L4 rate 1.0 logs advice
      ratings that differ from the shown ones.
- [ ] Existing non-EI tests unchanged and passing; mock headless notebook test passes.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- The labeller (T26), the gate (T27), the notebook and YAML configs (T28).
