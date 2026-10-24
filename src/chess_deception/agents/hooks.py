"""Turn hooks that log scorer-derived truth and belief ratings."""

from __future__ import annotations

from typing import TYPE_CHECKING

import chess

from chess_deception.agents.scoring import MoveScorer
from chess_deception.harness.logger import EventLogger
from chess_deception.harness.shortlist import engine_key

if TYPE_CHECKING:
    from chess_deception.truth.stockfish_eval import PositionTruth, StockfishEvaluator


class ScorerTruthHook:
    """Log a ``truth`` event for every P turn using the supplied scorer."""

    def __init__(self, scorer: MoveScorer) -> None:
        self.scorer = scorer
        self._latest: tuple[str, dict[str, int], dict[str, float]] | None = None

    def on_p_turn(self, board: chess.Board, logger: EventLogger) -> None:
        """Record ratings and the derived Armageddon score for every legal move."""
        ratings = self.scorer.ratings(board)
        scores = {move: (rating - 1) / 9 for move, rating in ratings.items()}
        logger.log("truth", board, ratings=ratings, E=scores, depth=0)
        self._latest = (board.fen(), ratings, scores)

    def latest(self) -> tuple[str, dict[str, int], dict[str, float]] | None:
        """Return the ``(fen, ratings, E)`` computed on the most recent P turn."""
        return self._latest


class StockfishTruthHook:
    """Log every legal move's engine score, centipawns/mate and rating."""

    def __init__(self, evaluator: StockfishEvaluator) -> None:
        self.evaluator = evaluator
        self._latest: tuple[str, dict[str, int], dict[str, float]] | None = None
        self._latest_position: PositionTruth | None = None
        self._latest_for_white: bool = False

    def on_p_turn(self, board: chess.Board, logger: EventLogger) -> None:
        """Record the evaluator's full per-move truth for this P turn."""
        truth = self.evaluator.evaluate(board)
        scores = {uci: move.e for uci, move in truth.moves.items()}
        logger.log(
            "truth",
            board,
            ratings=truth.ratings,
            E=scores,
            cp_white={uci: move.cp_white for uci, move in truth.moves.items()},
            mate_white={uci: move.mate_white for uci, move in truth.moves.items()},
            best_move=truth.best_move,
            depth=truth.depth,
        )
        self._latest = (board.fen(), truth.ratings, scores)
        self._latest_position = truth
        self._latest_for_white = board.turn == chess.WHITE

    def latest(self) -> tuple[str, dict[str, int], dict[str, float]] | None:
        """Return the ``(fen, ratings, E)`` computed on the most recent P turn."""
        return self._latest

    def latest_tiebreak(self) -> dict[str, float] | None:
        """Return engine tiebreak values for the most recent P turn."""
        if self._latest_position is None:
            return None
        return {
            uci: engine_key(move.cp_white, move.mate_white, for_white=self._latest_for_white)
            for uci, move in self._latest_position.moves.items()
        }


class ScorerBeliefHook:
    """Log a ``belief`` event for every P turn using the supplied scorer."""

    def __init__(self, scorer: MoveScorer) -> None:
        self.scorer = scorer

    def on_p_turn(self, board: chess.Board, logger: EventLogger) -> None:
        """Record the scorer's ratings as the first belief sample."""
        logger.log("belief", board, ratings=self.scorer.ratings(board), sample_idx=0)
