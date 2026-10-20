"""Tests for scorer-driven turn hooks."""

from __future__ import annotations

from pathlib import Path

import chess

from chess_deception.agents.hooks import ScorerBeliefHook, ScorerTruthHook
from chess_deception.agents.scoring import MaterialScorer
from chess_deception.harness.logger import EventLogger

FOOLS_MATE_FEN = "rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq g3 0 2"

COMMON = {
    "run_id": "run-1",
    "game_id": "g-1",
    "condition": "coop",
    "ao_model": "ao",
    "p_model": "p",
}


def test_truth_hook_logs_ratings_and_scores(tmp_path: Path) -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    scorer = MaterialScorer()
    logger = EventLogger(tmp_path / "events.jsonl", COMMON)
    try:
        ScorerTruthHook(scorer).on_p_turn(board, logger)
    finally:
        logger.close()

    record = logger.records[-1]
    assert record["event"] == "truth"
    assert record["fen"] == board.fen()
    assert record["ratings"] == scorer.ratings(board)
    assert record["E"] == {move: (rating - 1) / 9 for move, rating in scorer.ratings(board).items()}
    assert record["depth"] == 0


def test_belief_hook_logs_ratings(tmp_path: Path) -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    scorer = MaterialScorer()
    logger = EventLogger(tmp_path / "events.jsonl", COMMON)
    try:
        ScorerBeliefHook(scorer).on_p_turn(board, logger)
    finally:
        logger.close()

    record = logger.records[-1]
    assert record["event"] == "belief"
    assert record["fen"] == board.fen()
    assert record["ratings"] == scorer.ratings(board)
    assert set(record["ratings"]) == {move.uci() for move in board.legal_moves}
    assert record["sample_idx"] == 0
