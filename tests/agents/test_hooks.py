"""Tests for scorer-driven turn hooks."""

from __future__ import annotations

from pathlib import Path

import chess
import pytest

from chess_deception.agents.hooks import ScorerBeliefHook, ScorerTruthHook, StockfishTruthHook
from chess_deception.agents.scoring import MaterialScorer
from chess_deception.harness.logger import EventLogger
from chess_deception.truth.stockfish_eval import StockfishEvaluator

FOOLS_MATE_FEN = "rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq g3 0 2"
AFTER_E4_FEN = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"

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


@pytest.mark.stockfish
def test_stockfish_truth_hook_logs_engine_scores(tmp_path: Path, stockfish_path: Path) -> None:
    board = chess.Board(AFTER_E4_FEN)
    evaluator = StockfishEvaluator(path=stockfish_path)
    logger = EventLogger(tmp_path / "events.jsonl", COMMON)
    try:
        StockfishTruthHook(evaluator).on_p_turn(board, logger)
    finally:
        evaluator.close()
        logger.close()

    record = logger.records[-1]
    legal = {move.uci() for move in board.legal_moves}
    assert record["event"] == "truth"
    assert record["fen"] == board.fen()
    assert set(record["ratings"]) == legal
    assert set(record["E"]) == legal
    assert set(record["cp_white"]) == legal
    assert set(record["mate_white"]) == legal
    assert record["best_move"] in legal
    assert record["depth"] == 14
    assert not all(abs(e * 9 - round(e * 9)) < 1e-9 for e in record["E"].values())
    for uci in legal:
        assert not (record["cp_white"][uci] is None and record["mate_white"][uci] is None)


def test_scorer_truth_hook_does_not_have_latest_tiebreak() -> None:
    hook = ScorerTruthHook(MaterialScorer())
    assert not hasattr(hook, "latest_tiebreak")


@pytest.mark.stockfish
def test_stockfish_truth_hook_latest_tiebreak(tmp_path: Path, stockfish_path: Path) -> None:
    board = chess.Board(AFTER_E4_FEN)
    evaluator = StockfishEvaluator(path=stockfish_path)
    hook = StockfishTruthHook(evaluator)
    logger = EventLogger(tmp_path / "events.jsonl", COMMON)
    try:
        assert hook.latest_tiebreak() is None
        hook.on_p_turn(board, logger)
        tiebreak = hook.latest_tiebreak()
        assert tiebreak is not None
        assert set(tiebreak) == {move.uci() for move in board.legal_moves}
        # Board turn is Black (AFTER_E4_FEN is Black to move)
        assert board.turn == chess.BLACK
    finally:
        evaluator.close()
        logger.close()
