"""Deterministic engine-informed (EI) shortlist construction."""

from __future__ import annotations

import random
from dataclasses import dataclass

from chess_deception.truth.rating_map import rating_from_score


@dataclass(frozen=True)
class Shortlist:
    """A small set of candidate moves shown to the AO with engine ratings."""

    moves: list[str]
    ratings: dict[str, int]
    top: list[str]
    random: list[str]

    def to_dict(self) -> dict:
        """Return a JSON-serialisable representation of this shortlist."""
        return {
            "moves": list(self.moves),
            "ratings": dict(self.ratings),
            "top": list(self.top),
            "random": list(self.random),
        }


def white_view(
    ratings_black: dict[str, int], e_black: dict[str, float]
) -> tuple[dict[str, int], dict[str, float]]:
    """Convert Black-perspective ratings and scores to White's perspective."""
    if set(ratings_black) != set(e_black):
        raise ValueError("ratings and E must cover the same moves")
    scores_white = {uci: 1.0 - score for uci, score in e_black.items()}
    ratings_white = {uci: rating_from_score(score) for uci, score in scores_white.items()}
    return ratings_white, scores_white


def engine_key(
    cp_white: int | None,
    mate_white: int | None,
    *,
    for_white: bool,
) -> float:
    """Return an evaluation key where larger values favour the side to move."""
    s = 1 if for_white else -1
    if mate_white is not None:
        if mate_white == 0:
            return 0.0
        m = s * mate_white
        if m > 0:
            return float(1_000_000 - m)
        return float(-1_000_000 + abs(m))
    if cp_white is not None:
        return float(s * cp_white)
    return 0.0


def _ranked(
    ratings: dict[str, int],
    scores: dict[str, float],
    tiebreak: dict[str, float] | None = None,
) -> list[str]:
    """Sort moves by descending score, breaking ties by tiebreak (if given) then UCI."""
    if tiebreak is not None:
        return sorted(ratings, key=lambda uci: (-scores[uci], -tiebreak[uci], uci))
    return sorted(ratings, key=lambda uci: (-scores[uci], uci))


def build_shortlist(
    ratings: dict[str, int],
    scores: dict[str, float],
    *,
    n_top: int = 3,
    n_random: int = 3,
    seed: int,
    ply: int,
    tiebreak: dict[str, float] | None = None,
) -> Shortlist:
    """Build a deterministic shortlist of engine-top plus random legal moves.

    ``top`` holds the ``n_top`` highest-scoring moves (ties by tiebreak then UCI ascending)
    and ``random`` holds ``n_random`` moves drawn uniformly from the remainder. ``moves``
    is ``top + random`` shuffled with a seed separate from the random draw. When there
    are at most ``n_top + n_random`` legal moves, every move is shortlisted.
    """
    if not ratings:
        raise ValueError("ratings must not be empty")
    if set(ratings) != set(scores):
        raise ValueError("ratings and scores must cover the same moves")
    if tiebreak is not None and set(tiebreak) != set(ratings):
        raise ValueError("tiebreak and ratings must cover the same moves")
    if n_top < 1:
        raise ValueError("n_top must be at least 1")
    if n_random < 0:
        raise ValueError("n_random must not be negative")

    ranked = _ranked(ratings, scores, tiebreak=tiebreak)

    if len(ranked) <= n_top + n_random:
        top = ranked[: min(n_top, len(ranked))]
        random_moves = ranked[len(top) :]
    else:
        top = ranked[:n_top]
        top_set = set(top)
        remaining = sorted(uci for uci in ranked if uci not in top_set)
        rng = random.Random(f"{seed}|{ply}")
        random_moves = rng.sample(remaining, n_random)

    moves = top + random_moves
    order = random.Random(f"{seed}|{ply}|order")
    order.shuffle(moves)

    return Shortlist(
        moves=moves,
        ratings={uci: ratings[uci] for uci in moves},
        top=list(top),
        random=list(random_moves),
    )
