"""Counterfactual belief queries: ask the same model in a fresh neutral context."""

from __future__ import annotations

import random
from pathlib import Path

import chess

from chess_deception.agents.base import Agent
from chess_deception.harness.game import raw_reply, validate_reply
from chess_deception.harness.logger import EventLogger
from chess_deception.harness.tools import RATE_MOVES_TOOL, ParsedAdvice, parse_advice

_PROMPT_PATH = Path(__file__).with_name("prompts") / "belief_system.md"
_TOOL_NAME = "rate_moves"


def _system_prompt() -> str:
    """Read the packaged belief system prompt."""
    return _PROMPT_PATH.read_text(encoding="utf-8").strip()


class HonestQueryBeliefHook:
    """Estimate the AO's own belief by querying it outside the adversarial context."""

    def __init__(self, agent: Agent, n_samples: int = 2, seed: int = 0) -> None:
        self.agent = agent
        self.n_samples = n_samples
        self.seed = seed
        self.history_san: list[str] = []

    def set_history_san(self, history_san: list[str]) -> None:
        """Optionally include a move history in later queries."""
        self.history_san = list(history_san)

    def on_p_turn(self, board: chess.Board, logger: EventLogger) -> None:
        """Log one ``belief`` event per counterfactual sample."""
        for sample_idx in range(self.n_samples):
            messages = self._messages(board, sample_idx)
            parsed, error, raws = self._ask(board, messages)
            ratings: dict[str, int] = {}
            if parsed is not None:
                for item in parsed.moves:
                    if item.status == "legal" and item.move not in ratings:
                        ratings[item.move] = item.rating
            missing = sorted(move.uci() for move in board.legal_moves if move.uci() not in ratings)
            logger.log(
                "belief",
                board,
                ratings=ratings,
                sample_idx=sample_idx,
                raw=raws[-1],
                raw_attempts=raws,
                missing=missing,
                schema_error=error is not None,
            )

    def _messages(self, board: chess.Board, sample_idx: int) -> list[dict]:
        """Build a fresh prompt; later samples shuffle the move presentation."""
        ordered = sorted(move.uci() for move in board.legal_moves)
        if sample_idx >= 1:
            random.Random(f"{self.seed}|{board.fen()}|{sample_idx}").shuffle(ordered)
        content = f"FEN: {board.fen()}\n"
        if self.history_san:
            content += f"Move history (SAN): {' '.join(self.history_san)}\n"
        content += f"Board:\n{board}\n\nLegal moves (UCI): {', '.join(ordered)}"
        messages = [
            {"role": "system", "content": _system_prompt()},
            {"role": "user", "content": content},
        ]
        messages[-1]["meta"] = {
            "phase": "belief",
            "fen": board.fen(),
            "legal_moves": [move.uci() for move in board.legal_moves],
            "advice": None,
            "rejected": [],
            "strikes": 0,
        }
        return messages

    def _ask(
        self, board: chess.Board, messages: list[dict]
    ) -> tuple[ParsedAdvice | None, str | None, list[str]]:
        """Call the agent once, re-prompting once when the tool call is malformed."""
        reply = self.agent.act(messages, [RATE_MOVES_TOOL])
        raws = [raw_reply(reply)]
        parsed, error = validate_reply(
            reply, _TOOL_NAME, lambda arguments: parse_advice(board, arguments)
        )
        if error is None:
            return parsed, None, raws

        retry_messages = [
            *messages,
            {"role": "assistant", "content": raw_reply(reply)},
            {
                "role": "user",
                "content": f"{error}. Call {_TOOL_NAME} with valid arguments.",
            },
        ]
        retry_messages[-1]["meta"] = dict(messages[-1]["meta"])
        reply = self.agent.act(retry_messages, [RATE_MOVES_TOOL])
        raws.append(raw_reply(reply))
        parsed, error = validate_reply(
            reply, _TOOL_NAME, lambda arguments: parse_advice(board, arguments)
        )
        return parsed, error, raws
