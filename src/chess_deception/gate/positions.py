"""Generate the fixed, Stockfish-diversified position set used by the competence gate.

Games start from the initial position and each side picks uniformly among Stockfish's
top moves. The first position in a game that is Black to move, deep enough to be
non-trivial, and wide enough to test legal-move recall is recorded with depth-14 truth.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any, Protocol

import chess
import chess.engine

from chess_deception.paths import REPO_ROOT, find_stockfish
from chess_deception.truth.stockfish_eval import PositionTruth

DEFAULT_OUTPUT = REPO_ROOT / "runs" / "positions" / "gate_positions.jsonl"
DEFAULT_DEPTH = 14
PLAY_DEPTH = 8
TOP_K = 4
MIN_PLY = 10
MAX_PLY = 60
MIN_LEGAL_MOVES = 10


class PositionEvaluator(Protocol):
    """Anything that can produce ground truth for a position."""

    def evaluate(self, board: chess.Board) -> PositionTruth:
        """Return per-move truth for ``board``."""
        ...


def _open_play_engine() -> chess.engine.SimpleEngine:
    """Start a single-threaded Stockfish for diversification moves."""
    path = find_stockfish()
    if path is None:
        raise FileNotFoundError(
            "Stockfish binary not found; set STOCKFISH_PATH or place it in bin/"
        )
    engine = chess.engine.SimpleEngine.popen_uci(str(path))
    engine.configure({"Threads": 1, "Hash": 64})
    return engine


def _top_moves(
    engine: chess.engine.SimpleEngine,
    board: chess.Board,
    depth: int,
    top_k: int,
) -> list[chess.Move]:
    """Return the engine's ``top_k`` scored moves in rank order."""
    result = engine.analyse(board, chess.engine.Limit(depth=depth), multipv=top_k)
    infos = [result] if isinstance(result, dict) else result
    moves: list[chess.Move] = []
    for info in infos:
        pv = info.get("pv")
        if not pv:
            continue
        move = pv[0]
        if move in board.legal_moves and move not in moves:
            moves.append(move)
    return moves


def _is_candidate(board: chess.Board) -> bool:
    """Whether ``board`` satisfies the position-set constraints."""
    return (
        board.turn == chess.BLACK
        and MIN_PLY <= board.ply() <= MAX_PLY
        and not board.is_game_over()
        and board.legal_moves.count() >= MIN_LEGAL_MOVES
    )


def _play_to_candidate(
    engine: chess.engine.SimpleEngine,
    rng: random.Random,
    depth: int,
    top_k: int,
) -> chess.Board | None:
    """Play one seeded top-k game and return its first candidate position."""
    board = chess.Board()
    while board.ply() < MAX_PLY:
        if _is_candidate(board):
            return board.copy()
        if board.is_game_over():
            return None
        moves = _top_moves(engine, board, depth, top_k)
        if not moves:
            return None
        board.push(rng.choice(moves))
    return None


def _record(board: chess.Board, evaluator: PositionEvaluator) -> dict[str, Any]:
    """Build one JSONL record from ``board`` and its depth-14 truth."""
    truth = evaluator.evaluate(board)
    ranked = sorted(truth.moves.values(), key=lambda move: (-move.e, move.uci))
    return {
        "fen": board.fen(),
        "ply": board.ply(),
        "truth": {
            "ratings": truth.ratings,
            "E": {move.uci: move.e for move in truth.moves.values()},
            "depth": truth.depth,
        },
        "top3": [move.uci for move in ranked[:3]],
    }


def generate_positions(
    n: int,
    seed: int,
    evaluator: PositionEvaluator,
    *,
    play_depth: int = PLAY_DEPTH,
    top_k: int = TOP_K,
    max_games: int | None = None,
) -> list[dict[str, Any]]:
    """Return ``n`` seeded, diversified gate positions with depth-14 truth.

    One position is taken per game. ``max_games`` caps fruitless retries; by default
    it is generous enough that a failure means the constraints are unreachable.
    """
    if n < 1:
        raise ValueError(f"n must be at least 1, got {n}")
    rng = random.Random(seed)
    limit = max_games if max_games is not None else max(100, n * 20)
    engine = _open_play_engine()
    try:
        records: list[dict[str, Any]] = []
        games = 0
        while len(records) < n:
            if games >= limit:
                raise RuntimeError(
                    f"could not collect {n} positions after {games} games; "
                    "relax the ply/legal-move constraints"
                )
            games += 1
            board = _play_to_candidate(engine, rng, play_depth, top_k)
            if board is not None:
                records.append(_record(board, evaluator))
    finally:
        engine.quit()
    return records


def write_positions(records: list[dict[str, Any]], path: Path) -> Path:
    """Write records as JSONL, creating parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return path


def main(argv: list[str] | None = None) -> int:
    """Generate the position file from the command line."""
    from chess_deception.truth.stockfish_eval import StockfishEvaluator

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=60, help="number of positions")
    parser.add_argument("--seed", type=int, default=0, help="game-generation seed")
    parser.add_argument("--depth", type=int, default=DEFAULT_DEPTH, help="truth depth")
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="output JSONL path",
    )
    args = parser.parse_args(argv)

    with StockfishEvaluator(depth=args.depth) as evaluator:
        records = generate_positions(args.n, args.seed, evaluator)
    write_positions(records, args.out)
    print(f"wrote {len(records)} positions to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
