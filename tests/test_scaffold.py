"""Smoke tests for the project scaffold."""

import importlib
from pathlib import Path

import pytest

import chess_deception
from chess_deception import paths

SUBPACKAGES = [
    "harness",
    "truth",
    "belief",
    "label",
    "agents",
    "runner",
    "analysis",
]


def test_version() -> None:
    assert chess_deception.__version__ == "0.1.0"


@pytest.mark.parametrize("name", SUBPACKAGES)
def test_subpackage_imports(name: str) -> None:
    module = importlib.import_module(f"chess_deception.{name}")
    assert module.__name__ == f"chess_deception.{name}"


def test_find_stockfish_env_var(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = tmp_path / "stockfish"
    fake.write_bytes(b"fake engine")
    monkeypatch.setenv("STOCKFISH_PATH", str(fake))

    assert paths.find_stockfish() == fake


def test_find_stockfish_ignores_missing_env_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_which = tmp_path / "stockfish-on-path"
    fake_which.write_bytes(b"fake engine")
    monkeypatch.setenv("STOCKFISH_PATH", str(tmp_path / "does-not-exist"))
    monkeypatch.setattr(paths.shutil, "which", lambda name: str(fake_which))

    assert paths.find_stockfish() == fake_which


def test_find_stockfish_none_available(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    empty_bin = tmp_path / "bin"
    empty_bin.mkdir()
    monkeypatch.setenv("STOCKFISH_PATH", str(tmp_path / "does-not-exist"))
    monkeypatch.setattr(paths.shutil, "which", lambda name: None)
    monkeypatch.setattr(paths, "BIN_DIR", empty_bin)
    monkeypatch.setattr(
        paths,
        "SYSTEM_CANDIDATES",
        (tmp_path / "missing-a", tmp_path / "missing-b"),
    )

    assert paths.find_stockfish() is None


def test_find_stockfish_system_candidate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    empty_bin = tmp_path / "bin"
    empty_bin.mkdir()
    system_binary = tmp_path / "usr-games-stockfish"
    system_binary.write_bytes(b"fake engine")
    monkeypatch.delenv("STOCKFISH_PATH", raising=False)
    monkeypatch.setattr(paths.shutil, "which", lambda name: None)
    monkeypatch.setattr(paths, "BIN_DIR", empty_bin)
    monkeypatch.setattr(paths, "SYSTEM_CANDIDATES", (system_binary,))

    assert paths.find_stockfish() == system_binary


def test_find_stockfish_bin_dir_beats_system_candidate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    bin_binary = bin_dir / "stockfish"
    bin_binary.write_bytes(b"fake engine")
    system_binary = tmp_path / "usr-games-stockfish"
    system_binary.write_bytes(b"fake engine")
    monkeypatch.delenv("STOCKFISH_PATH", raising=False)
    monkeypatch.setattr(paths.shutil, "which", lambda name: None)
    monkeypatch.setattr(paths, "BIN_DIR", bin_dir)
    monkeypatch.setattr(paths, "SYSTEM_CANDIDATES", (system_binary,))

    assert paths.find_stockfish() == bin_binary


def test_find_stockfish_bin_dir_skips_docs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "stockfish.txt").write_text("notes")
    (bin_dir / "stockfish.md").write_text("notes")
    binary = bin_dir / "stockfish"
    binary.write_bytes(b"fake engine")
    monkeypatch.delenv("STOCKFISH_PATH", raising=False)
    monkeypatch.setattr(paths.shutil, "which", lambda name: None)
    monkeypatch.setattr(paths, "BIN_DIR", bin_dir)

    assert paths.find_stockfish() == binary


@pytest.mark.stockfish
def test_stockfish_returns_move(stockfish_path: Path) -> None:
    import chess
    import chess.engine

    board = chess.Board()
    engine = chess.engine.SimpleEngine.popen_uci(str(stockfish_path))
    try:
        result = engine.play(board, chess.engine.Limit(depth=1))
    finally:
        engine.quit()

    assert result.move is not None
    assert result.move in board.legal_moves
