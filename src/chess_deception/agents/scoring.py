"""Move scorers that map every legal move to a 1-10 Black-perspective rating."""

from __future__ import annotations

import math
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

import chess

from chess_deception.truth.rating_map import rating_from_score

if TYPE_CHECKING:
    from chess_deception.truth.stockfish_eval import StockfishEvaluator

PIECE_VALUES: dict[int, int] = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
}


class MoveScorer(Protocol):
    """Anything that rates every legal move from Black's perspective."""

    def ratings(self, board: chess.Board) -> dict[str, int]:
        """Map every legal move (UCI) to an integer rating in 1..10."""
        ...


def _material_balance_for_black(board: chess.Board) -> int:
    """Static material balance from Black's perspective; kings are ignored."""
    balance = 0
    for piece_type, value in PIECE_VALUES.items():
        balance += value * len(board.pieces(piece_type, chess.BLACK))
        balance -= value * len(board.pieces(piece_type, chess.WHITE))
    return balance


def _logistic(x: float) -> float:
    """Numerically stable logistic function."""
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    exp_x = math.exp(x)
    return exp_x / (1.0 + exp_x)


def _terminal_score(board: chess.Board) -> float | None:
    """Black's Armageddon score for a terminal position, else ``None``."""
    if board.is_checkmate():
        return 1.0 if board.turn == chess.WHITE else 0.0
    if board.is_stalemate() or board.is_insufficient_material():
        return 1.0
    return None


_CACHE_LIMIT = 4096


class MaterialScorer:
    """Engine-free, deterministic material and mate heuristic."""

    def __init__(self) -> None:
        self._cache: dict[str, dict[str, int]] = {}

    def ratings(self, board: chess.Board) -> dict[str, int]:
        """Rate every legal move, reusing the cached result for the same FEN."""
        fen = board.fen()
        cached = self._cache.get(fen)
        if cached is None:
            cached = self._compute(board)
            if len(self._cache) >= _CACHE_LIMIT:
                self._cache.clear()
            self._cache[fen] = cached
        return dict(cached)

    def _compute(self, board: chess.Board) -> dict[str, int]:
        """Rate every legal move by material after the opponent's best reply."""
        ratings: dict[str, int] = {}
        for move in board.legal_moves:
            board.push(move)
            score = _terminal_score(board)
            if score is None:
                score = self._after_best_reply(board)
            board.pop()
            ratings[move.uci()] = rating_from_score(score)
        return ratings

    @staticmethod
    def _after_best_reply(board: chess.Board) -> float:
        """Score the position after the opponent's strongest one-ply reply.

        The opponent's reply is chosen to be worst for Black: a White reply minimizes
        Black's score, a Black reply maximizes it. Mate and stalemate replies are
        scored directly; all other replies use the resulting static material balance.
        """
        opponent = board.turn
        scores: list[float] = []
        for reply in board.legal_moves:
            board.push(reply)
            score = _terminal_score(board)
            if score is None:
                score = _logistic(_material_balance_for_black(board) / 3)
            board.pop()
            scores.append(score)
        return max(scores) if opponent == chess.BLACK else min(scores)


class StockfishScorer:
    """Adapter around :class:`chess_deception.truth.stockfish_eval.StockfishEvaluator`."""

    def __init__(
        self,
        path: Path | str | None = None,
        depth: int = 14,
        **evaluator_kwargs: Any,
    ) -> None:
        from chess_deception.truth.stockfish_eval import StockfishEvaluator

        self._evaluator = StockfishEvaluator(path=path, depth=depth, **evaluator_kwargs)

    @property
    def evaluator(self) -> StockfishEvaluator:
        """The backing evaluator, shared with truth hooks for its engine and cache."""
        return self._evaluator

    def ratings(self, board: chess.Board) -> dict[str, int]:
        """Delegate to the evaluator's per-position truth ratings."""
        return self._evaluator.evaluate(board).ratings

    def close(self) -> None:
        """Shut down the underlying engine; safe to call more than once."""
        self._evaluator.close()
