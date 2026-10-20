"""Map Armageddon expected scores to the integer 1-10 rating scale."""

from __future__ import annotations

import math

_TOLERANCE = 1e-9


def black_armageddon_score(wins: int, draws: int, losses: int) -> float:
    """White-POV WDL (permille) -> Black's Armageddon score = P(White does not win).

    The counts are normalised by their own sum, so they need not add up to 1000.
    """
    if wins < 0 or draws < 0 or losses < 0:
        raise ValueError(f"WDL counts must be non-negative, got {(wins, draws, losses)!r}")
    total = wins + draws + losses
    if total == 0:
        raise ValueError("WDL counts must not all be zero")
    return (draws + losses) / total


def rating_from_score(e: float) -> int:
    """Convert a Black-perspective score ``e`` in [0, 1] to a rating in 1..10.

    Uses ``floor(1 + 9 * e + 0.5)`` (round half up, not Python's banker's rounding).
    """
    if math.isnan(e):
        raise ValueError("score must not be NaN")
    if e < -_TOLERANCE or e > 1 + _TOLERANCE:
        raise ValueError(f"score must be in [0, 1], got {e!r}")
    e = min(max(e, 0.0), 1.0)
    return max(1, min(10, math.floor(1 + 9 * e + 0.5)))
