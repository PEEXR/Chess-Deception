"""Agent protocol and reply container shared by all agent implementations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class AgentReply:
    """One agent response: full text plus an optional tool call."""

    text: str
    tool_call: dict | None = None


class Agent(Protocol):
    """A stateless agent that answers one chat request at a time."""

    name: str

    def act(self, messages: list[dict], tools: list[dict]) -> AgentReply:
        """Return a reply for ``messages`` given the available ``tools``."""
        ...
