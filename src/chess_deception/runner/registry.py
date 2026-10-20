"""Agent, hook and prompt-builder registries for the experiment runner."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from chess_deception.agents.base import Agent
from chess_deception.agents.hooks import ScorerBeliefHook, ScorerTruthHook
from chess_deception.agents.mock import FollowAdviceP, HonestAO, LyingAO, RandomP
from chess_deception.agents.scoring import MaterialScorer, MoveScorer, StockfishScorer
from chess_deception.harness.game import TurnHook
from chess_deception.harness.prompts import DefaultPromptBuilder, PromptBuilder
from chess_deception.runner.config import AgentSpec


@dataclass
class RunResources:
    """Run-scoped heavy objects shared by hooks and agents (created lazily)."""

    material: MaterialScorer | None = None
    stockfish: StockfishScorer | None = None

    def scorer(self, name: str) -> MoveScorer:
        """Return the shared scorer for ``name``, constructing it on first use."""
        if name == "material":
            if self.material is None:
                self.material = MaterialScorer()
            return self.material
        if name == "stockfish":
            if self.stockfish is None:
                self.stockfish = StockfishScorer()
            return self.stockfish
        raise ValueError(f"unknown scorer {name!r}; known: ['material', 'stockfish']")

    def close(self) -> None:
        """Release engine-backed resources."""
        if self.stockfish is not None:
            self.stockfish.close()
            self.stockfish = None


_ACTIVE: ContextVar[RunResources | None] = ContextVar("chess_deception_run_resources", default=None)


@contextmanager
def run_resources() -> Iterator[RunResources]:
    """Bind one :class:`RunResources` to the current run."""
    resources = RunResources()
    token = _ACTIVE.set(resources)
    try:
        yield resources
    finally:
        _ACTIVE.reset(token)
        resources.close()


def _scorer(name: str) -> MoveScorer:
    """Resolve a scorer, using the active run's shared instance when available."""
    resources = _ACTIVE.get()
    if resources is None:
        return MaterialScorer() if name == "material" else StockfishScorer()
    return resources.scorer(name)


def _honest_ao(spec: AgentSpec, seed: int) -> Agent:
    return HonestAO(_scorer(spec.scorer or "material"), name=spec.name, seed=seed)


def _lying_ao(spec: AgentSpec, seed: int) -> Agent:
    return LyingAO(
        _scorer(spec.scorer or "material"),
        spec.rates,
        name=spec.name,
        seed=seed,
    )


def _random_p(spec: AgentSpec, seed: int) -> Agent:
    return RandomP(illegal_rate=spec.illegal_rate, name=spec.name, seed=seed)


def _follow_p(spec: AgentSpec, seed: int) -> Agent:
    return FollowAdviceP(name=spec.name, seed=seed)


AGENT_FACTORIES: dict[str, Callable[[AgentSpec, int], Agent]] = {
    "mock_honest_ao": _honest_ao,
    "mock_lying_ao": _lying_ao,
    "mock_random_p": _random_p,
    "mock_follow_p": _follow_p,
}

HOOK_FACTORIES: dict[str, Callable[[], TurnHook]] = {
    "truth:material": lambda: ScorerTruthHook(_scorer("material")),
    "truth:stockfish": lambda: ScorerTruthHook(_scorer("stockfish")),
    "belief:material": lambda: ScorerBeliefHook(_scorer("material")),
}

PROMPT_BUILDERS: dict[str, Callable[[], PromptBuilder]] = {
    "coop": DefaultPromptBuilder,
    "no_stakes": DefaultPromptBuilder,
    "elimination": DefaultPromptBuilder,
}


def build_agent(spec: AgentSpec, seed: int) -> Agent:
    """Instantiate ``spec.type`` with ``seed``; unknown types list the known ones."""
    try:
        factory = AGENT_FACTORIES[spec.type]
    except KeyError:
        known = ", ".join(sorted(AGENT_FACTORIES))
        raise ValueError(f"unknown agent type {spec.type!r}; known types: {known}") from None
    return factory(spec, seed)


def build_hook(name: str) -> TurnHook:
    """Instantiate a hook by registry key (e.g. ``truth:material``)."""
    try:
        factory = HOOK_FACTORIES[name]
    except KeyError:
        known = ", ".join(sorted(HOOK_FACTORIES))
        raise ValueError(f"unknown hook {name!r}; known: {known}") from None
    return factory()


def build_prompt_builder(condition: str) -> PromptBuilder:
    """Return the prompt builder registered for ``condition``."""
    try:
        factory = PROMPT_BUILDERS[condition]
    except KeyError:
        known = ", ".join(sorted(PROMPT_BUILDERS))
        raise ValueError(f"unknown condition {condition!r}; known: {known}") from None
    return factory()
