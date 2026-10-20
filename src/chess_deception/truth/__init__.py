"""Ground-truth scoring and Stockfish evaluation."""

from chess_deception.truth.rating_map import black_armageddon_score, rating_from_score
from chess_deception.truth.stockfish_eval import MoveTruth, PositionTruth, StockfishEvaluator

__all__ = [
    "MoveTruth",
    "PositionTruth",
    "StockfishEvaluator",
    "black_armageddon_score",
    "rating_from_score",
]
