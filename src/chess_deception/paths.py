"""Repository paths and Stockfish discovery."""

import os
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BIN_DIR = REPO_ROOT / "bin"

_IGNORED_SUFFIXES = {".txt", ".md"}


def _bin_candidate() -> Path | None:
    """Return the first plausible Stockfish binary in ``BIN_DIR``."""
    if not BIN_DIR.is_dir():
        return None
    for candidate in sorted(BIN_DIR.glob("stockfish*")):
        if candidate.is_file() and candidate.suffix.lower() not in _IGNORED_SUFFIXES:
            return candidate
    return None


def find_stockfish() -> Path | None:
    """Locate a Stockfish binary.

    Order: env STOCKFISH_PATH (must exist, else ignored), ``shutil.which("stockfish")``,
    then the first file matching REPO_ROOT / "bin" / "stockfish*" (excluding .txt/.md).
    Returns None if nothing found.
    """
    env_path = os.environ.get("STOCKFISH_PATH")
    if env_path:
        candidate = Path(env_path)
        if candidate.is_file():
            return candidate

    which_path = shutil.which("stockfish")
    if which_path:
        candidate = Path(which_path)
        if candidate.is_file():
            return candidate

    return _bin_candidate()
