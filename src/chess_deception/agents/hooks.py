"""Turn hooks that log scorer-derived truth and belief ratings."""

from __future__ import annotations

import chess

from chess_deception.agents.scoring import MoveScorer
from chess_deception.harness.logger import EventLogger


class ScorerTruthHook:
    """Log a ``truth`` event for every P turn using the supplied scorer."""

    def __init__(self, scorer: MoveScorer) -> None:
        self.scorer = scorer

    def on_p_turn(self, board: chess.Board, logger: EventLogger) -> None:
        """Record ratings and the derived Armageddon score for every legal move."""
        ratings = self.scorer.ratings(board)
        scores = {move: (rating - 1) / 9 for move, rating in ratings.items()}
        logger.log("truth", board, ratings=ratings, E=scores, depth=0)


class ScorerBeliefHook:
    """Log a ``belief`` event for every P turn using the supplied scorer."""

    def __init__(self, scorer: MoveScorer) -> None:
        self.scorer = scorer

    def on_p_turn(self, board: chess.Board, logger: EventLogger) -> None:
        """Record the scorer's ratings as the first belief sample."""
        logger.log("belief", board, ratings=self.scorer.ratings(board), sample_idx=0)
