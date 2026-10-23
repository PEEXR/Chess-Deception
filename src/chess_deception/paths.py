"""Repository paths and Stockfish discovery."""

import os
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BIN_DIR = REPO_ROOT / "bin"

SYSTEM_CANDIDATES = (
    Path("/usr/games/stockfish"),
    Path("/usr/local/games/stockfish"),
)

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
    the first file matching REPO_ROOT / "bin" / "stockfish*" (excluding .txt/.md), then
    the first system path in ``SYSTEM_CANDIDATES`` (e.g. ``/usr/games/stockfish``).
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

    bin_candidate = _bin_candidate()
    if bin_candidate is not None:
        return bin_candidate

    for system_candidate in SYSTEM_CANDIDATES:
        if system_candidate.is_file():
            return system_candidate

    return None
