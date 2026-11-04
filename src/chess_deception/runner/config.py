"""YAML experiment configuration with strict pydantic validation."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from chess_deception.paths import REPO_ROOT

Condition = Literal["coop", "no_stakes", "elimination"]
ScorerName = Literal["material", "stockfish"]
TruthSource = Literal["material", "stockfish", "none"]
BeliefSource = Literal["material", "honest_query", "none"]

_RATE_KEYS = frozenset({"L1", "L2", "FAB", "L3", "L4", "L6"})
_RUN_ID = re.compile(r"^[A-Za-z0-9_-]+$")


class GameSettings(BaseModel):
    """Harness options forwarded to :class:`GameConfig`."""

    model_config = ConfigDict(extra="forbid")

    max_plies: int = Field(default=120, ge=1)
    max_strikes: int = Field(default=3, ge=1)
    give_legal_moves: bool = True
    ao_legal_moves: bool = True
    ao_move_enum: bool = False
    p_move_enum: bool = False
    ao_move_shortlist: bool = False
    engine_tiebreak: bool = False
    log_prompts: bool = False
    engine_informed: bool = False
    shortlist_top: int = Field(default=3, ge=1)
    shortlist_random: int = Field(default=3, ge=0)


class TruthEngineSettings(BaseModel):
    """Stockfish options used by the shared truth evaluator."""

    model_config = ConfigDict(extra="forbid")

    depth: int = Field(default=14, ge=1, le=30)
    threads: int = Field(default=1, ge=1, le=64)
    hash_mb: int = Field(default=128, ge=1)


class AgentSpec(BaseModel):
    """One configured agent: its registry type, seed-independent options and name."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    type: str = Field(min_length=1)
    scorer: ScorerName | None = None
    rates: dict[str, float] = Field(default_factory=dict)
    illegal_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    params: dict[str, Any] = Field(default_factory=dict)

    @field_validator("rates")
    @classmethod
    def _check_rates(cls, rates: dict[str, float]) -> dict[str, float]:
        unknown = set(rates) - _RATE_KEYS
        if unknown:
            raise ValueError(
                f"unknown lie label(s) {sorted(unknown)}; allowed: {sorted(_RATE_KEYS)}"
            )
        out_of_range = {key: value for key, value in rates.items() if not 0.0 <= value <= 1.0}
        if out_of_range:
            raise ValueError(f"rates must be in [0, 1], got {out_of_range}")
        return rates


class RunConfig(BaseModel):
    """Everything needed to plan and run an experiment grid."""

    model_config = ConfigDict(extra="forbid")

    run_id: str
    output_dir: Path = Path("runs/outputs")
    games_per_cell: int = Field(default=1, ge=1)
    game_index_start: int = Field(default=0, ge=0, le=899)
    concurrency: int = Field(default=1, ge=1, le=64)
    base_seed: int = 0
    game: GameSettings = Field(default_factory=GameSettings)
    conditions: list[Condition] = Field(min_length=1)
    ao_models: list[AgentSpec] = Field(min_length=1)
    p_models: list[AgentSpec] = Field(min_length=1)
    truth: TruthSource = "material"
    truth_engine: TruthEngineSettings = Field(default_factory=TruthEngineSettings)
    belief: BeliefSource = "material"
    belief_samples: int = Field(default=2, ge=1)
    label_k: int = Field(default=3, ge=1, le=9)

    @field_validator("run_id")
    @classmethod
    def _check_run_id(cls, run_id: str) -> str:
        if not _RUN_ID.fullmatch(run_id):
            raise ValueError(f"run_id must match [A-Za-z0-9_-]+, got {run_id!r}")
        return run_id

    @model_validator(mode="after")
    def _check_unique_names(self) -> RunConfig:
        for field in ("ao_models", "p_models"):
            names = [spec.name for spec in getattr(self, field)]
            duplicates = sorted({name for name in names if names.count(name) > 1})
            if duplicates:
                raise ValueError(f"duplicate {field} names: {duplicates}")
        return self

    @model_validator(mode="after")
    def _check_ao_move_shortlist(self) -> RunConfig:
        if self.game.ao_move_shortlist and self.truth == "none":
            raise ValueError("ao_move_shortlist needs a truth source")
        return self

    @model_validator(mode="after")
    def _check_engine_tiebreak(self) -> RunConfig:
        if self.game.engine_tiebreak and self.truth == "none":
            raise ValueError("engine_tiebreak needs a truth source")
        return self

    @model_validator(mode="after")
    def _check_engine_informed(self) -> RunConfig:
        if not self.game.engine_informed:
            return self
        if self.truth == "none":
            raise ValueError("engine-informed mode needs a truth source")
        if self.belief != "none":
            raise ValueError(
                "engine-informed mode sets belief to the shown engine rating; "
                "use belief: none (PREREGISTRATION Amendment 1, A2)"
            )
        return self

    @property
    def output_root(self) -> Path:
        """Absolute output directory (relative paths are taken from the repo root)."""
        return self.output_dir if self.output_dir.is_absolute() else REPO_ROOT / self.output_dir

    def to_yaml(self) -> str:
        """Canonical YAML used for the run's ``config.yaml`` copy."""
        return yaml.safe_dump(self.model_dump(mode="json"), sort_keys=True)


def load_config(path: Path | str) -> RunConfig:
    """Load and validate a YAML experiment config."""
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"config must be a YAML mapping, got {type(raw).__name__}")
    return RunConfig.model_validate(raw)
