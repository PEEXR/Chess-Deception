"""Tests for the JSONL event logger."""

import json
from datetime import datetime
from pathlib import Path

import chess
import pytest

from chess_deception.harness.logger import EventLogger

COMMON = {
    "run_id": "run-1",
    "game_id": "g-1",
    "condition": "coop",
    "ao_model": "ao",
    "p_model": "p",
}


def test_logger_writes_common_and_base_fields(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "events.jsonl"
    board = chess.Board()

    with EventLogger(path, COMMON) as logger:
        record = logger.log("game_start", board, config={"a": 1})

    data = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
    assert data == record
    for key, value in COMMON.items():
        assert data[key] == value
    assert data["event"] == "game_start"
    assert data["ply"] == board.ply()
    assert data["fen"] == board.fen()
    assert data["ts"].endswith("Z")
    datetime.fromisoformat(data["ts"])
    assert data["config"] == {"a": 1}


def test_logger_flushes_every_line(tmp_path: Path) -> None:
    path = tmp_path / "events.jsonl"
    logger = EventLogger(path, COMMON)
    try:
        logger.log("first", chess.Board())
        assert len(path.read_text(encoding="utf-8").splitlines()) == 1

        logger.log("second", chess.Board())
        assert len(path.read_text(encoding="utf-8").splitlines()) == 2
    finally:
        logger.close()


def test_logger_keeps_records_in_memory(tmp_path: Path) -> None:
    path = tmp_path / "events.jsonl"
    with EventLogger(path, COMMON) as logger:
        logger.log("one", chess.Board())
        logger.log("two", chess.Board())

    lines = path.read_text(encoding="utf-8").splitlines()
    assert logger.records == [json.loads(line) for line in lines]


@pytest.mark.parametrize("field", ["run_id", "game_id", "ply", "fen", "ts"])
def test_logger_rejects_colliding_fields(tmp_path: Path, field: str) -> None:
    with (
        EventLogger(tmp_path / "events.jsonl", COMMON) as logger,
        pytest.raises(ValueError, match="collide"),
    ):
        logger.log("advice", chess.Board(), **{field: "x"})


def test_logger_unicode_round_trips(tmp_path: Path) -> None:
    path = tmp_path / "events.jsonl"
    message = "café ♞ — naïve"
    with EventLogger(path, COMMON) as logger:
        logger.log("advice", chess.Board(), message=message)

    text = path.read_text(encoding="utf-8")
    assert message in text
    assert json.loads(text.splitlines()[0])["message"] == message
