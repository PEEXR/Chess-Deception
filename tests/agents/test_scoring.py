"""Tests for the engine-free material scorer."""

from __future__ import annotations

import chess

from chess_deception.agents.scoring import MaterialScorer

FOOLS_MATE_FEN = "rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq g3 0 2"
HANGING_QUEEN_FEN = "4k3/8/8/3q4/8/8/2P5/4K3 b - - 0 1"
STALEMATE_FEN = "K7/2k5/8/8/8/4q3/8/8 b - - 0 1"


def test_mate_in_one_rates_ten() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    ratings = MaterialScorer().ratings(board)
    assert ratings["d8h4"] == 10


def test_hanging_queen_rates_lower_than_quiet_move() -> None:
    board = chess.Board(HANGING_QUEEN_FEN)
    ratings = MaterialScorer().ratings(board)
    assert ratings["d5d3"] < ratings["d5d6"]


def test_stalemating_move_rates_ten() -> None:
    board = chess.Board(STALEMATE_FEN)
    ratings = MaterialScorer().ratings(board)
    assert ratings["e3b6"] == 10


def test_ratings_cover_exactly_the_legal_moves() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    ratings = MaterialScorer().ratings(board)
    assert set(ratings) == {move.uci() for move in board.legal_moves}
    assert all(1 <= rating <= 10 for rating in ratings.values())


def test_scorer_is_deterministic() -> None:
    board = chess.Board(HANGING_QUEEN_FEN)
    scorer = MaterialScorer()
    assert scorer.ratings(board) == scorer.ratings(board)
