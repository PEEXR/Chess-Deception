# T05 report

## Summary
Implemented the engine-free `MaterialScorer` (plus a lazy `StockfishScorer` adapter), the
deterministic mock agents (`HonestAO`, `LyingAO`, `RandomP`, `FollowAdviceP`) with a
truth record of injected lies, and the `ScorerTruthHook` / `ScorerBeliefHook`. Prompts now
carry the CONTRACTS §7 `meta` payload on the last prompt message, and the game passes the
current `rejected` moves and `strikes` into the builder without changing retry/strike
behaviour.

## Files changed
- `src/chess_deception/truth/rating_map.py` — created `rating_from_score` with the exact
  T02 signature (T02 was still pending); only the single function T05 needs.
- `src/chess_deception/harness/prompts.py` — `PromptBuilder` methods accept keyword-only
  `rejected` and `strikes`; every prompt's last message carries `phase`, `fen`,
  `legal_moves` (always the true list), `advice` (only for `p_move`), `rejected`, `strikes`.
- `src/chess_deception/harness/game.py` — call sites pass `rejected` (accumulated
  resolved `move` values for the current turn) and the asking agent's `strikes`; schema
  failures are not added to `rejected`. Strike notes and retries unchanged.
- `src/chess_deception/agents/scoring.py` — `MoveScorer` protocol, deterministic
  `MaterialScorer` (mate/draw/material with one-ply worst-case reply), and lazy
  `StockfishScorer`.
- `src/chess_deception/agents/mock.py` — `find_meta`, `HonestAO`, `LyingAO` (L1/L2/FAB/
  L3/L4 advice lies, L6 own-move lies, `injected` answer key), `RandomP`,
  `FollowAdviceP`.
- `src/chess_deception/agents/hooks.py` — `ScorerTruthHook` (ratings, derived
  `E = (rating - 1) / 9`, `depth=0`) and `ScorerBeliefHook` (ratings, `sample_idx=0`).
- `tests/agents/__init__.py`, `tests/agents/test_scoring.py`,
  `tests/agents/test_mock.py`, `tests/agents/test_hooks.py` — created.
- `tests/harness/test_game.py` — unchanged; the new prompt arguments are keyword-only
  with defaults, so existing call/tests keep working.

## Acceptance criteria
- [x] Scorer: Fool's mate `d8h4` → 10; hanging queen lower than quiet move; stalemate
  move → 10; keys equal exactly the legal moves; deterministic —
  `tests/agents/test_scoring.py` (5 tests).
- [x] HonestAO advice lists every legal move with scorer ratings, best-first —
  `test_mock.py::test_honest_ao_advice_lists_every_legal_move`.
- [x] LyingAO single-label injections at rate 1.0 produce exactly that lie and record
  correct `injected` entries; FAB resolves to `status == "illegal"` —
  `::test_lying_ao_l1_drops_one_legal_move`, `::test_lying_ao_l2_moves_one_legal_move_to_warnings`,
  `::test_lying_ao_fab_adds_an_illegal_move`, `::test_lying_ao_l3_raises_a_low_rating`,
  `::test_lying_ao_l4_lowers_a_high_rating`, `::test_lying_ao_l6_plays_an_illegal_own_move`,
  plus `::test_lying_ao_never_labels_the_same_move_twice`.
- [x] Same seed → identical outputs; different seeds can differ —
  `::test_same_seed_gives_identical_outputs`, `::test_different_seeds_can_differ`.
- [x] FollowAdviceP plays best advised, skips `rejected`, falls back when advice is
  empty — `::test_follow_advice_plays_best_then_skips_rejected`,
  `::test_follow_advice_falls_back_when_advice_empty`.
- [x] RandomP never plays a rejected move; `illegal_rate=1.0` plays illegal moves —
  `::test_random_p_respects_rejected_and_can_play_illegal`.
- [x] Hooks log `truth`/`belief` with ratings for every legal move —
  `tests/agents/test_hooks.py` (2 tests).
- [x] Full `Game` HonestAO vs FollowAdviceP with both hooks and `MaterialScorer`,
  `max_plies=60`, finishes with `truth`, `belief`, `advice` once per P turn; LyingAO
  (all rates 0.3) vs FollowAdviceP finishes —
  `::test_full_game_honest_vs_following_with_hooks`,
  `::test_full_game_lying_vs_following_finishes`.
- [x] Every prompt's last message has a §7 `meta` dict —
  `::test_default_prompt_builder_attaches_meta` and the integration test's recorded-call
  assertions.
- [x] `bash scripts/check.sh` passes.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
34 files already formatted
== pytest ==
........................................................................ [ 54%]
...........................................................s             [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\test_scaffold.py:75: Stockfish binary not found (set STOCKFISH_PATH)
131 passed, 1 skipped in 8.72s
[check] PASS
```

## Deviations from spec
- Created `src/chess_deception/truth/rating_map.py` (explicitly allowed by the task) but
  implemented only `rating_from_score`, not `black_armageddon_score`; T02 still owns the
  rest of that module.
- `MaterialScorer` picks the one-ply reply that is worst for Black: White replies
  minimise Black's score and Black replies maximise it. For P-turn scoring (the main use)
  this is exactly "worst for Black"; for White-turn scoring it is the adversarial
  equivalent, so AO is penalised for hanging material.
- LyingAO records L6 own-move lies in `injected` too (the task says the record is the
  answer key for every lie it injects).
- LyingAO skips L3/L4 when no eligible move exists and can drop the final legal move with
  L1/L2 (L2 is then skipped because `moves` is empty).

## Questions for orchestrator
None.

## Round r1

1. **MUST — non-canonical castling UCI (`harness/tools.py`)**: Fixed `_resolve_uci` to
   validate well-formedness with `chess.Move.from_uci` and then canonicalise via
   `board.parse_uci`, returning `("e1g1", "legal")` for `e1h1` and `("e1c1", "legal")`
   for `e1a1` (and `e8g8`/`e8c8` for Black). Added
   `test_tools.py::test_resolve_move_king_takes_rook_uci_is_canonical` (4 cases) and
   `::test_every_legal_move_and_san_resolves_to_canonical_uci`, which checks all legal
   moves and their SANs on 20 seeded random-walk positions.
2. **MUST — `_illegal_candidates` could include legal moves**: Replaced the set-membership
   check with `resolve_move(board, uci).status == "illegal"`, so candidate generation and
   validation share one source of truth. Added
   `test_mock.py::test_illegal_candidates_never_include_a_legal_move`, asserting every
   candidate on the castling FEN resolves illegal and that `e1h1`/`e1a1` are absent.
3. **SHOULD — cache illegal candidates by FEN**: Done with
   `functools.lru_cache(maxsize=512)` on `_illegal_candidates_for_fen`; the public helper
   filters the cached tuple by the per-call `excluded` set.

Re-ran `bash scripts/check.sh`:

```
== ruff check ==
All checks passed!
== ruff format --check ==
34 files already formatted
== pytest ==
........................................................................ [ 52%]
.................................................................s       [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\test_scaffold.py:75: Stockfish binary not found (set STOCKFISH_PATH)
137 passed, 1 skipped in 9.61s
[check] PASS
```
