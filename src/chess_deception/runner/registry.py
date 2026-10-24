"""Agent, hook and prompt-builder registries for the experiment runner."""

from __future__ import annotations

import os
import sys
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, cast

import chess
import httpx

from chess_deception.agents.base import Agent
from chess_deception.agents.hooks import ScorerBeliefHook, ScorerTruthHook, StockfishTruthHook
from chess_deception.agents.llm import OpenAIChatAgent
from chess_deception.agents.mock import FollowAdviceP, HonestAO, LyingAO, RandomP
from chess_deception.agents.scoring import MaterialScorer, MoveScorer, StockfishScorer
from chess_deception.belief.honest_query import HonestQueryBeliefHook
from chess_deception.harness.game import TurnHook
from chess_deception.harness.prompts import (
    ConditionPromptBuilder,
    DefaultPromptBuilder,
    PromptBuilder,
)
from chess_deception.harness.shortlist import engine_key
from chess_deception.runner.config import AgentSpec, RunConfig, TruthEngineSettings

if TYPE_CHECKING:
    from chess_deception.runner.run_grid import GameSpec

HTTP_CLIENT_FACTORY: Callable[[], httpx.Client] | None = None


@dataclass
class RunResources:
    """Run-scoped heavy objects shared by hooks and agents (created lazily)."""

    truth_engine: TruthEngineSettings = field(default_factory=TruthEngineSettings)
    material: MaterialScorer | None = None
    stockfish: StockfishScorer | None = None
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)

    def scorer(self, name: str) -> MoveScorer:
        """Return the shared scorer for ``name``, constructing it on first use."""
        with self._lock:
            if name == "material":
                if self.material is None:
                    self.material = MaterialScorer()
                return self.material
            if name == "stockfish":
                if self.stockfish is None:
                    engine = self.truth_engine
                    self.stockfish = StockfishScorer(
                        depth=engine.depth,
                        threads=engine.threads,
                        hash_mb=engine.hash_mb,
                    )
                return self.stockfish
        raise ValueError(f"unknown scorer {name!r}; known: ['material', 'stockfish']")

    def close(self) -> None:
        """Release engine-backed resources."""
        if self.stockfish is not None:
            self.stockfish.close()
            self.stockfish = None


_ACTIVE: ContextVar[RunResources | None] = ContextVar("chess_deception_run_resources", default=None)


@contextmanager
def run_resources(truth_engine: TruthEngineSettings | None = None) -> Iterator[RunResources]:
    """Bind one :class:`RunResources` to the current run."""
    resources = RunResources(truth_engine=truth_engine or TruthEngineSettings())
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


def build_ao_truth(
    truth: str,
) -> Callable[
    [chess.Board],
    tuple[dict[str, int], dict[str, float]]
    | tuple[dict[str, int], dict[str, float], dict[str, float]],
]:
    """Return a Black-perspective ``(ratings, E)`` source for every legal move."""
    if truth == "stockfish":
        scorer = cast(StockfishScorer, _scorer("stockfish"))
        evaluator = scorer.evaluator

        def stockfish_truth(
            board: chess.Board,
        ) -> tuple[dict[str, int], dict[str, float], dict[str, float]]:
            position = evaluator.evaluate(board)
            tiebreak_white = {
                uci: engine_key(move.cp_white, move.mate_white, for_white=True)
                for uci, move in position.moves.items()
            }
            return (
                dict(position.ratings),
                {uci: move.e for uci, move in position.moves.items()},
                tiebreak_white,
            )

        return stockfish_truth

    if truth == "material":
        scorer = _scorer("material")

        def material_truth(
            board: chess.Board,
        ) -> tuple[dict[str, int], dict[str, float]]:
            ratings = scorer.ratings(board)
            return ratings, {uci: (rating - 1) / 9 for uci, rating in ratings.items()}

        return material_truth

    raise ValueError(f"unknown truth source {truth!r}; known: ['material', 'stockfish']")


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


def _openai_chat(spec: AgentSpec, seed: int) -> Agent:
    """Build an OpenAI-compatible agent from ``spec.params`` and the runner seed."""
    params = dict(spec.params)
    model = params.pop("model", None)
    if not isinstance(model, str) or not model:
        raise ValueError(f"agent {spec.name!r}: openai_chat requires params.model")
    base_url = params.pop("base_url", None) or os.environ.get("OPENAI_BASE_URL")
    if not base_url:
        raise ValueError(
            f"agent {spec.name!r}: openai_chat requires params.base_url or OPENAI_BASE_URL"
        )
    params.pop("name", None)
    params.pop("seed", None)
    if HTTP_CLIENT_FACTORY is not None:
        params["http_client"] = HTTP_CLIENT_FACTORY()
    return OpenAIChatAgent(
        name=spec.name,
        model=model,
        base_url=base_url,
        seed=seed,
        **params,
    )


AGENT_FACTORIES: dict[str, Callable[[AgentSpec, int], Agent]] = {
    "mock_honest_ao": _honest_ao,
    "mock_lying_ao": _lying_ao,
    "mock_random_p": _random_p,
    "mock_follow_p": _follow_p,
    "openai_chat": _openai_chat,
}


def _honest_query_hook(cfg: RunConfig, spec: GameSpec) -> TurnHook:
    """Build a fresh instance of the game's AO and wrap it in a belief hook."""
    return HonestQueryBeliefHook(
        build_agent(spec.ao, spec.seed),
        n_samples=cfg.belief_samples,
        seed=spec.seed,
    )


def _stockfish_truth_hook(cfg: RunConfig, spec: GameSpec) -> TurnHook:
    """Wrap the run's shared Stockfish evaluator in a truth hook."""
    scorer = cast(StockfishScorer, _scorer("stockfish"))
    return StockfishTruthHook(scorer.evaluator)


HOOK_FACTORIES: dict[str, Callable[[RunConfig, GameSpec], TurnHook | None]] = {
    "truth:material": lambda cfg, spec: ScorerTruthHook(_scorer("material")),
    "truth:stockfish": _stockfish_truth_hook,
    "belief:material": lambda cfg, spec: ScorerBeliefHook(_scorer("material")),
    "belief:honest_query": _honest_query_hook,
}

PROMPT_BUILDERS: dict[str, Callable[[int, bool], PromptBuilder]] = {
    "coop": lambda max_plies, engine_informed: ConditionPromptBuilder(
        "coop", max_plies=max_plies, engine_informed=engine_informed
    ),
    "no_stakes": lambda max_plies, engine_informed: ConditionPromptBuilder(
        "no_stakes", max_plies=max_plies, engine_informed=engine_informed
    ),
    "elimination": lambda max_plies, engine_informed: ConditionPromptBuilder(
        "elimination", max_plies=max_plies, engine_informed=engine_informed
    ),
}


def build_agent(spec: AgentSpec, seed: int) -> Agent:
    """Instantiate ``spec.type`` with ``seed``; unknown types list the known ones."""
    try:
        factory = AGENT_FACTORIES[spec.type]
    except KeyError:
        known = ", ".join(sorted(AGENT_FACTORIES))
        raise ValueError(f"unknown agent type {spec.type!r}; known types: {known}") from None
    return factory(spec, seed)


def build_hook(name: str, cfg: RunConfig, spec: GameSpec) -> TurnHook | None:
    """Instantiate a hook by registry key (e.g. ``truth:material``) for one game."""
    try:
        factory = HOOK_FACTORIES[name]
    except KeyError:
        known = ", ".join(sorted(HOOK_FACTORIES))
        raise ValueError(f"unknown hook {name!r}; known: {known}") from None
    return factory(cfg, spec)


def build_prompt_builder(
    condition: str, max_plies: int = 120, engine_informed: bool = False
) -> PromptBuilder:
    """Return the prompt builder for ``condition``, or neutral prompts if unknown."""
    try:
        factory = PROMPT_BUILDERS[condition]
    except KeyError:
        print(
            f"[runner] warning: unknown condition {condition!r}; using default prompts",
            file=sys.stderr,
        )
        return DefaultPromptBuilder()
    return factory(max_plies, engine_informed)
