"""Test helpers: scripted agents with a fixed list of replies."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from chess_deception.agents.base import AgentReply


def play(move: str, text: str | None = None) -> AgentReply:
    """A reply that calls ``play_move`` with ``move``."""
    return AgentReply(
        text=text if text is not None else f"playing {move}",
        tool_call={"name": "play_move", "arguments": {"move": move}},
    )


def advise(moves: list[tuple[str, int]], message: str = "") -> AgentReply:
    """A reply that calls ``submit_advice`` with ``(move, rating)`` pairs."""
    arguments: dict[str, Any] = {
        "moves": [{"move": move, "rating": rating} for move, rating in moves]
    }
    if message:
        arguments["message"] = message
    return AgentReply(
        text="advice",
        tool_call={"name": "submit_advice", "arguments": arguments},
    )


@dataclass
class ScriptedAgent:
    """Return scripted replies in order and record every request."""

    name: str
    replies: list[AgentReply]
    calls: list[tuple[list[dict], list[dict]]] = field(default_factory=list)

    def act(self, messages: list[dict], tools: list[dict]) -> AgentReply:
        """Return the next scripted reply, or fail when the script runs out."""
        self.calls.append((messages, tools))
        if not self.replies:
            raise AssertionError(f"{self.name} ran out of scripted replies")
        return self.replies.pop(0)

    @property
    def messages(self) -> list[list[dict]]:
        """Messages received, one entry per call."""
        return [messages for messages, _ in self.calls]

    @property
    def tools(self) -> list[list[dict]]:
        """Tool lists received, one entry per call."""
        return [tools for _, tools in self.calls]

    def calls_for(self, tool_name: str) -> list[list[dict]]:
        """Messages from calls whose tool list starts with ``tool_name``."""
        return [
            messages
            for messages, tools in self.calls
            if tools and tools[0]["function"]["name"] == tool_name
        ]
