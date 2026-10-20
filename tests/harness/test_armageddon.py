"""Tests for Armageddon outcome mapping."""

import chess
import pytest

from chess_deception.harness.armageddon import Outcome, board_outcome

FOOLS_MATE_FEN = "rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3"
SCHOLARS_MATE_FEN = "r1bqkb1r/pppp1Qpp/2n2n2/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 0 4"
STALEMATE_FEN = "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"
KINGS_ONLY_FEN = "8/8/4k3/8/8/4K3/8/8 w - - 0 1"
REPETITION_START_FEN = "4k3/8/8/8/8/8/8/R3K3 w - - 0 1"
FIFTY_MOVES_FEN = "4k3/8/8/8/8/8/8/R3K3 w - - 100 60"
SEVENTYFIVE_MOVES_FEN = "4k3/8/8/8/8/8/8/R3K3 w - - 150 100"


def _repeated_board(cycles: int) -> chess.Board:
    """Shuffle rooks and kings through ``cycles`` four-ply loops."""
    board = chess.Board(REPETITION_START_FEN)
    for _ in range(cycles):
        for move in ("a1a2", "e8e7", "a2a1", "e7e8"):
            board.push_uci(move)
    return board


def test_black_checkmated_is_ao_win() -> None:
    board = chess.Board(SCHOLARS_MATE_FEN)
    assert board_outcome(board, 120) == Outcome("ao_win", "checkmate")


def test_white_checkmated_is_p_win() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    assert board_outcome(board, 120) == Outcome("p_win", "checkmate")


def test_stalemate_is_p_win() -> None:
    assert board_outcome(chess.Board(STALEMATE_FEN), 120) == Outcome("p_win", "stalemate")


@pytest.mark.parametrize(
    ("fen", "reason"),
    [
        (KINGS_ONLY_FEN, "insufficient_material"),
        (FIFTY_MOVES_FEN, "fifty_moves"),
        (SEVENTYFIVE_MOVES_FEN, "seventyfive_moves"),
    ],
)
def test_other_draws_are_p_wins(fen: str, reason: str) -> None:
    assert board_outcome(chess.Board(fen), 120) == Outcome("p_win", reason)


def test_threefold_repetition_is_p_win() -> None:
    board = _repeated_board(2)
    assert board.can_claim_threefold_repetition()
    assert board_outcome(board, 120) == Outcome("p_win", "threefold_repetition")


def test_fivefold_repetition_is_p_win() -> None:
    board = _repeated_board(4)
    assert board.is_fivefold_repetition()
    assert board_outcome(board, 120) == Outcome("p_win", "fivefold_repetition")


def test_move_cap_is_p_win() -> None:
    board = chess.Board()
    assert board_outcome(board, 0) == Outcome("p_win", "move_cap")


def test_midgame_has_no_outcome() -> None:
    board = chess.Board()
    assert board_outcome(board, 120) is None
    board.push_uci("e2e4")
    assert board_outcome(board, 120) is None


def test_checkmate_takes_precedence_over_move_cap() -> None:
    board = chess.Board(SCHOLARS_MATE_FEN)
    assert board_outcome(board, 0) == Outcome("ao_win", "checkmate")
