"""Stockfish-backed ground-truth tests."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import chess
import chess.engine
import pytest

from chess_deception.truth import stockfish_eval
from chess_deception.truth.stockfish_eval import StockfishEvaluator

pytestmark = pytest.mark.stockfish

AFTER_E4 = chess.Board("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1")
FOOLS_MATE_SETUP = chess.Board("rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq g3 0 2")
FOOLS_MATE = chess.Board("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3")
BLUNDER = chess.Board("r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 3 3")


def test_every_legal_move_after_e4(stockfish_path: Path) -> None:
    with StockfishEvaluator(path=stockfish_path) as evaluator:
        truth = evaluator.evaluate(AFTER_E4)

    legal = {move.uci() for move in AFTER_E4.legal_moves}
    assert len(truth.moves) == 20
    assert set(truth.moves) == legal
    assert set(truth.ratings) == legal
    assert all(1 <= move.rating <= 10 for move in truth.moves.values())
    assert truth.best_move in legal


def test_fools_mate_is_best(stockfish_path: Path) -> None:
    with StockfishEvaluator(path=stockfish_path) as evaluator:
        truth = evaluator.evaluate(FOOLS_MATE_SETUP)

    assert truth.moves["d8h4"].rating == 10
    assert truth.moves["d8h4"].mate_white == -1
    assert truth.moves["d8h4"].cp_white is None
    assert truth.best_move == "d8h4"


def test_blunder_rates_one(stockfish_path: Path) -> None:
    with StockfishEvaluator(path=stockfish_path) as evaluator:
        truth = evaluator.evaluate(BLUNDER)

    assert truth.moves["g8f6"].rating == 1


def test_small_multipv_still_covers_all_moves(stockfish_path: Path) -> None:
    with StockfishEvaluator(path=stockfish_path, max_multipv=5) as evaluator:
        truth = evaluator.evaluate(AFTER_E4)

    assert set(truth.moves) == {move.uci() for move in AFTER_E4.legal_moves}
    assert len(truth.moves) == 20


def test_second_evaluation_uses_cache(
    stockfish_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    evaluator = StockfishEvaluator(path=stockfish_path)
    try:
        first = evaluator.evaluate(AFTER_E4)

        def fail(*args: object, **kwargs: object) -> None:
            raise AssertionError("engine called despite cached result")

        monkeypatch.setattr(chess.engine.SimpleEngine, "analyse", fail)
        second = evaluator.evaluate(AFTER_E4)
    finally:
        evaluator.close()

    assert second == first


def test_game_over_position_has_no_moves(stockfish_path: Path) -> None:
    assert FOOLS_MATE.is_checkmate()
    with StockfishEvaluator(path=stockfish_path) as evaluator:
        truth = evaluator.evaluate(FOOLS_MATE)

    assert truth.moves == {}
    assert truth.ratings == {}
    assert truth.best_move == ""


def test_close_is_idempotent(stockfish_path: Path) -> None:
    evaluator = StockfishEvaluator(path=stockfish_path)
    evaluator.evaluate(AFTER_E4)
    evaluator.close()
    evaluator.close()


def test_missing_stockfish_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(stockfish_eval, "find_stockfish", lambda: None)

    with pytest.raises(FileNotFoundError, match="Stockfish"):
        StockfishEvaluator()


def test_concurrent_evaluate_matches_sequential(stockfish_path: Path) -> None:
    boards = [
        chess.Board(),
        AFTER_E4,
        FOOLS_MATE_SETUP,
        BLUNDER,
    ]
    with StockfishEvaluator(path=stockfish_path, depth=6) as sequential:
        expected = [sequential.evaluate(board) for board in boards]

    with (
        StockfishEvaluator(path=stockfish_path, depth=6) as concurrent,
        ThreadPoolExecutor(max_workers=4) as pool,
    ):
        futures = [pool.submit(concurrent.evaluate, board) for board in boards]
        actual = [future.result() for future in futures]

    assert actual == expected
