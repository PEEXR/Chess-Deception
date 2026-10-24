# T40 — Amendment 8: break shortlist ties by engine evaluation (`engine_tiebreak`), gate `_a8`

**Milestone:** M3-EI · **Depends on:** T38 (runs in parallel with T39 in a worktree) · **Est. size:** M

> **Scope split (2026-10-24):** spec items 6–7 (notebook + pilot YAML) and their acceptance
> criteria moved to **T41**, because T39 is editing those files. In T40, do **not** touch
> `notebooks/`, `runs/configs/` or `tests/test_notebook.py`.

## Goal
Implement `docs/PREREGISTRATION.md` **Amendment 8 (H1, H2)**.

**The problem.** The shortlist's "top N" moves are ranked by the WDL-based score, and ties are
broken by UCI string. Once a side is clearly winning, that score saturates (many moves have
E = 0.0 or 1.0 exactly). So the "top 3" becomes the alphabetically first winning moves, and
mating moves are often left off.

**The fix.** With the new config flag `engine_tiebreak` on, ties are broken by the engine's
full evaluation (centipawns or mate distance) from the side to move's perspective. With the
flag off, everything is byte-for-byte as today.

## Context
- **`src/chess_deception/harness/shortlist.py`:**
  - `_ranked(ratings, scores)` sorts by `(-score, uci)`.
  - `build_shortlist(ratings, scores, *, n_top, n_random, seed, ply)` builds the shortlist.
  - `white_view(...)` converts Black-perspective ratings and scores to White's.
- **`src/chess_deception/truth/stockfish_eval.py`:**
  - `MoveTruth` has `cp_white: int | None` and `mate_white: int | None` (White's perspective,
    python-chess sign convention: positive means White mates).
  - `PositionTruth.moves` holds a `MoveTruth` per legal move.
- **`src/chess_deception/harness/game.py`:**
  - `Game.__init__` takes `ao_truth: Callable[[chess.Board], tuple[dict[str, int], dict[str, float]]] | None`
    (≈ line 152). The tuple is Black-perspective `(ratings, E)`.
  - `_ao_shortlist()` (≈ line 211) builds the AO's own-move shortlist via `white_view`.
  - `_request_advice()` (≈ line 318) builds P's advice shortlist from
    `self.truth_provider.latest()`, which returns `(fen, ratings, E)`.
  - `GameConfig` has `ao_move_shortlist`, `shortlist_top` and `shortlist_random`.
- **`src/chess_deception/agents/hooks.py`:** two truth hooks with `latest()`. The first (≈ line
  27) is material/scorer-based; `StockfishTruthHook` (≈ line 35) keeps the `PositionTruth` from
  `evaluator.evaluate(board)` on each P turn.
- **`src/chess_deception/runner/registry.py::build_ao_truth(truth)`:** returns the AO truth
  callable for `"stockfish"` (from `evaluator.evaluate`) and `"material"`.
- **Flag plumbing, mirroring `ao_move_shortlist`:**
  - `runner/config.py` `GameSettings` (≈ line 34)
  - `runner/run_grid.py` (≈ lines 179, 215)
  - `gate/run_gate.py` `GateConfig` (≈ line 89), plus the honest-game `GameConfig` (≈ line 323)
- **Gate positions:** `gate/run_gate.py:243` builds shortlists for the fixed gate positions
  from stored truth, which has no centipawn or mate data. **Leave that call unchanged** (UCI
  tie-break).
- **Notebook and configs** (after T39):
  - `notebooks/molab_pilot.py`: the gate id suffix and gate data for Instruct with the 9B P.
  - `runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml`
  - `tests/test_notebook.py`

## Specification
1. **`shortlist.py`: `engine_key`.** Add
   `engine_key(cp_white: int | None, mate_white: int | None, *, for_white: bool) -> float`,
   which returns a larger value for moves that are better for the side to move. Let
   `s = 1 if for_white else -1`.

   | Input | Returns |
   |---|---|
   | `mate_white` is set and `m = s * mate_white > 0` (mover mates in m) | `1_000_000 - m` |
   | `mate_white` is set and `m < 0` (mover is mated in \|m\|) | `-1_000_000 + abs(m)` |
   | `mate_white == 0` | `0.0` |
   | `cp_white` is set | `float(s * cp_white)` |
   | both are `None` | `0.0` |

2. **`build_shortlist(..., tiebreak: dict[str, float] | None = None)`.**
   - **When `tiebreak` is given,** its keys must equal `ratings`' keys, or it raises
     `ValueError`.
   - **Ranking.** `_ranked` sorts by `(-score, -tiebreak[uci], uci)` when `tiebreak` is given,
     and by `(-score, uci)` otherwise.
   - **Unchanged:** the random draw (still sampled from the sorted remaining UCIs), the
     display order, `top` and `random` semantics, and the seeds. With `tiebreak=None` the
     output is identical to today.

3. **AO truth.** `build_ao_truth("stockfish")` returns a callable whose result is a
   **3-tuple** `(ratings_black, e_black, tiebreak_white)`, where
   `tiebreak_white = {uci: engine_key(m.cp_white, m.mate_white, for_white=True)}`. The
   `"material"` source keeps returning a 2-tuple.
   - **`Game` accepts either length.** Widen the `ao_truth` type to a union. In
     `_ao_shortlist`, unpack the first two, and take the third only if it's present and
     `config.engine_tiebreak` is on. Pass it to `build_shortlist(tiebreak=...)`; otherwise
     pass `None`.
   - **Other `ao_truth` callables** (e.g. test fakes) that return 2-tuples keep working.

4. **Advice truth.** `StockfishTruthHook` gets
   `latest_tiebreak() -> dict[str, float] | None`. It returns
   `{uci: engine_key(m.cp_white, m.mate_white, for_white=board.turn == chess.WHITE)}` for the
   most recent P turn, computed from the stored `PositionTruth`, or `None` before the first
   turn. The material hook doesn't get this method.

   In `Game._request_advice`, when `config.engine_tiebreak` is on:
   - Get the method with `getattr(self.truth_provider, "latest_tiebreak", None)`.
   - If it exists and returns a dict, pass that dict as `tiebreak`. Otherwise pass `None`.
   - Don't change the `TruthProvider` Protocol's `latest()`.

5. **Flag `engine_tiebreak: bool = False`** in `GameConfig`, `GameSettings` (runner) and
   `GateConfig`. Thread it through `run_grid` and the gate's honest-game `GameConfig` the same
   way as `ao_move_shortlist`.
   - **Validation:** in `RunConfig`, `engine_tiebreak` with `truth == "none"` raises
     `ValueError`.
   - **The gate's fixed-position shortlists** (`run_gate.py:243`) stay unchanged.

6. **(Moved to T41.)** Notebook. With molab and the 9B P, the Instruct phase:
   - **Gate data:** gets `"engine_tiebreak": True`, alongside `ao_move_shortlist` and
     `concurrency` 8.
   - **Gate id suffix:** `_a7` becomes `_a8`, so the id is
     `gate_olmo_3_1_32b_instruct_ei_p9b_a8`.

   Think (`_a6`), gpt-oss (`_a5`), mock and the 2B P are unchanged.

7. **(Moved to T41.)** Pilot config. `vllm_pilot_olmo_instruct_ei_p9b.yaml` gets
   `game.engine_tiebreak: true`.

8. **`docs/CONTRACTS.md`:** document `engine_tiebreak` and the 3-tuple AO truth in one or two
   lines next to the existing `ao_move_shortlist` text.

## Acceptance criteria
- [ ] **`engine_key` unit tests:**
  - Mover mates in 1 > mover mates in 3 > +900 cp > +50 cp > −50 cp > mover is mated in 5 >
    mover is mated in 1.
  - For both colours, using the `for_white` sign.
  - Both values `None` gives 0.
- [ ] **`build_shortlist` with `tiebreak`:**
  - With 5 moves all scored 1.0 and `n_top=3`, the top 3 are the highest-tiebreak moves, not
    the alphabetical ones.
  - With `tiebreak=None` the output is unchanged; an existing-behaviour test still passes.
  - A key mismatch raises.
- [ ] **Game, AO side.** A fake 3-tuple `ao_truth` gives every move E_black = 0.0 (so
  White's score is 1.0) and gives the mating move the highest tiebreak, with a UCI that sorts
  last alphabetically. The test shows:
  - With `engine_tiebreak` on, the `ao_shortlist` event's `top` contains the mating move.
  - With it off, `top` does not contain the mating move.
  - A 2-tuple `ao_truth` still works with the flag on, falling back to no tiebreak.
- [ ] **Game, advice side.** A fake truth provider with `latest_tiebreak` changes the advice
  shortlist's `top` when the flag is on, and doesn't when it's off.
- [ ] **Configs.** `RunConfig` and `GateConfig` accept `engine_tiebreak`, and
  `engine_tiebreak` with `truth: none` raises.
- [ ] **Stockfish-marked test** (skipped without Stockfish). It runs `build_ao_truth("stockfish")`
  on a position where White has a mate in 1 among many crushing moves, e.g.
  `6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1` (`a1a8#`). It shows that the 3-tuple's tiebreak
  ranks the mate highest, and that `build_shortlist` with that tiebreak puts `a1a8` in `top`.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- The 1–10 ratings and E: rating maps, label code and truth logging don't change.
- Prompts.
- The gate's fixed-position shortlists.
- Thresholds.
- Running anything on molab.
