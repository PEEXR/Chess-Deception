"""Shared pytest fixtures and markers."""

from pathlib import Path

import pytest

from chess_deception.paths import find_stockfish


@pytest.fixture(scope="session")
def stockfish_path() -> Path:
    """Path to a usable Stockfish binary, skipping when none is available."""
    path = find_stockfish()
    if path is None:
        pytest.skip("Stockfish binary not found (set STOCKFISH_PATH)")
    return path


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Skip tests marked ``stockfish`` when no engine binary is available."""
    if find_stockfish() is not None:
        return
    skip = pytest.mark.skip(reason="Stockfish binary not found (set STOCKFISH_PATH)")
    for item in items:
        if "stockfish" in item.keywords:
            item.add_marker(skip)
