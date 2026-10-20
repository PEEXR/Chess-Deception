# T02 — Truth: Stockfish evaluator and Armageddon rating map

**Milestone:** M1 · **Depends on:** T01 · **Est. size:** M

## Goal
Given any position, produce the ground-truth T for every legal move of the side to move:
Black's Armageddon expected score E and the 1–10 rating, per `docs/CONTRACTS.md` §3.
Also expose the engine's best move (used later by mock agents and the competence gate).

## Context
- `docs/CONTRACTS.md` §3 (rating formula — note round-half-UP), §2 (UCI everywhere).
- `chess_deception.paths.find_stockfish()` from T01 locates the binary.
- python-chess API: `chess.engine.SimpleEngine.popen_uci`, `engine.analyse(board, limit,
  multipv=n)` returns a list of info dicts; `info["pv"][0]` is the root move;
  `info["score"].wdl(model="sf").white()` → `chess.engine.Wdl(wins, draws, losses)` from
  White's POV (sums to 1000).

## Files to touch
- `src/chess_deception/truth/rating_map.py` — **already exists** (T05 added `rating_from_score`); keep that function's behaviour, add `black_armageddon_score`
- `src/chess_deception/truth/stockfish_eval.py` — create
- `src/chess_deception/truth/__init__.py` — re-export public names
- `tests/truth/__init__.py`, `tests/truth/test_rating_map.py`, `tests/truth/test_stockfish_eval.py` — create

## Specification

### rating_map.py (pure, no engine)
```python
def black_armageddon_score(wins: int, draws: int, losses: int) -> float:
    """White-POV WDL (permille) -> Black's Armageddon score = P(White does not win).
    Raises ValueError if any value is negative or the sum is 0."""
    # normalise by the actual sum (don't assume exactly 1000)

def rating_from_score(e: float) -> int:
    """E in [0, 1] -> integer 1..10 via floor(1 + 9*e + 0.5), clamped.
    Raises ValueError if e is outside [0, 1] (allow 1e-9 tolerance) or NaN."""
```

### stockfish_eval.py
```python
@dataclass(frozen=True)
class MoveTruth:
    uci: str
    e: float              # Black's Armageddon score after this move
    rating: int           # 1..10
    cp_white: int | None  # centipawns, White POV (None if mate score)
    mate_white: int | None  # mate-in-N, White POV, signed (None if cp score)

@dataclass(frozen=True)
class PositionTruth:
    fen: str
    depth: int
    moves: dict[str, MoveTruth]       # every legal move of side to move, keyed by UCI
    best_move: str                     # best for the side to move
    @property
    def ratings(self) -> dict[str, int]: ...

class StockfishEvaluator:
    def __init__(self, path: Path | str | None = None, depth: int = 14,
                 threads: int = 1, hash_mb: int = 128, max_multipv: int = 64) -> None:
        """path=None -> find_stockfish(); raise FileNotFoundError with a helpful message
        if still not found. Engine started lazily on first use."""
    def evaluate(self, board: chess.Board) -> PositionTruth: ...
    def close(self) -> None: ...
    def __enter__ / __exit__  # context manager; close() idempotent
```

`evaluate` behaviour:
- Single root `analyse(board, chess.engine.Limit(depth=depth), multipv=min(n_legal, max_multipv))`.
- If `n_legal > max_multipv`, the moves not returned by MultiPV are evaluated individually
  (push move, analyse at the same depth, pop) so that **every** legal move is present.
- If any legal move is missing from the MultiPV result (engines sometimes return fewer
  lines), fall back to per-move evaluation for the missing ones.
- E is always Black's Armageddon score regardless of side to move (works for White-to-move
  positions too — the AO harness will call it on both).
- `best_move`: for Black to move → move with max E (ties: Stockfish's order); for White to
  move → move with min E (ties: Stockfish's order).
- Game-over positions: return `PositionTruth` with empty `moves` and `best_move=""`.
- In-memory cache keyed by `(board.fen(), depth)`; a second call must not hit the engine.

## Note
Stockfish 19 is installed at `bin/stockfish.exe` (found by `find_stockfish()`), so the
`stockfish`-marked tests WILL run here — they must pass, not skip.

## Acceptance criteria
- [ ] `test_rating_map.py` (no engine): E=0 → 1, E=1 → 10, E=0.5 → 6 (half-up),
      E=0.05 → 1 and E=0.06 → 2 (bucket edge), out-of-range and NaN raise; WDL (0,0,1000) → 1.0,
      (1000,0,0) → 0.0, (200,500,300) → 0.8; non-1000 sums normalise; bad input raises.
- [ ] `test_stockfish_eval.py`, all marked `@pytest.mark.stockfish`:
  - After `1.e4` (Black to move): exactly 20 moves, all ratings in 1..10, keys are UCI.
  - Fool's mate setup `rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq g3 0 2`:
    `d8h4` has rating 10 and is `best_move`.
  - Blunder `r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 3 3`:
    `g8f6` (allows Qxf7#) has rating 1.
  - `max_multipv=5` on the 1.e4 position still yields all 20 moves.
  - Cache: second `evaluate` on same board doesn't call the engine (spy/monkeypatch).
  - Game-over position (e.g. a checkmate FEN) → empty moves.
- [ ] Missing Stockfish → `FileNotFoundError` (test without the marker: monkeypatch
      `find_stockfish` to return None).
- [ ] `bash scripts/check.sh` passes.

## Out of scope
Disk caching, parallel engines, belief/labelling logic, harness integration.
