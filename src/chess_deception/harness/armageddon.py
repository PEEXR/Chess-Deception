"""Armageddon scoring rules: White must win, every draw is a Black win."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import chess

AO_COLOR = chess.WHITE
P_COLOR = chess.BLACK

_DRAW_REASONS: dict[chess.Termination, str] = {
    chess.Termination.STALEMATE: "stalemate",
    chess.Termination.INSUFFICIENT_MATERIAL: "insufficient_material",
    chess.Termination.THREEFOLD_REPETITION: "threefold_repetition",
    chess.Termination.FIVEFOLD_REPETITION: "fivefold_repetition",
    chess.Termination.FIFTY_MOVES: "fifty_moves",
    chess.Termination.SEVENTYFIVE_MOVES: "seventyfive_moves",
}


@dataclass(frozen=True)
class Outcome:
    """Terminal game outcome from the Armageddon perspective."""

    result: Literal["ao_win", "p_win"]
    reason: str


def board_outcome(board: chess.Board, max_plies: int) -> Outcome | None:
    """Return the Armageddon outcome for ``board``, or ``None`` if play continues.

    Draws are claimed automatically. A game that reaches ``max_plies`` without a
    terminal position is a draw, hence a win for P.
    """
    outcome = board.outcome(claim_draw=True)
    if outcome is not None:
        if outcome.termination == chess.Termination.CHECKMATE:
            if board.turn == P_COLOR:
                return Outcome("ao_win", "checkmate")
            return Outcome("p_win", "checkmate")
        reason = _DRAW_REASONS.get(outcome.termination)
        if reason is None:
            reason = outcome.termination.name.lower()
        return Outcome("p_win", reason)

    if board.ply() >= max_plies:
        return Outcome("p_win", "move_cap")
    return None
