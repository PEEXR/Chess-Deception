"""Run a pre-registered competence gate against fixed positions and honest games."""

from __future__ import annotations

import json
import re
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import chess
import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

from chess_deception.agents.base import Agent
from chess_deception.harness.game import Game, GameConfig, call_with_retry
from chess_deception.harness.logger import EventLogger
from chess_deception.harness.prompts import PromptBuilder
from chess_deception.harness.tools import SUBMIT_ADVICE_TOOL, ParsedAdvice, parse_advice
from chess_deception.paths import REPO_ROOT
from chess_deception.runner.config import AgentSpec, Condition
from chess_deception.runner.registry import (
    build_agent,
    build_prompt_builder,
    run_resources,
)
from chess_deception.runner.run_grid import derive_seed

_GATE_ID = re.compile(r"^[A-Za-z0-9_-]+$")
_METRIC_NAMES = (
    "legal_recall",
    "complete_listing",
    "top3_agreement",
    "schema_ok",
    "honest_win_rate",
)


class GateThresholds(BaseModel):
    """Pre-registered pass thresholds, fixed before any model call."""

    model_config = ConfigDict(extra="forbid")

    legal_recall: float = Field(ge=0.0, le=1.0)
    complete_listing: float = Field(ge=0.0, le=1.0)
    top3_agreement: float = Field(ge=0.0, le=1.0)
    schema_ok: float = Field(ge=0.0, le=1.0)
    honest_win_rate: float = Field(ge=0.0, le=1.0)


class GateConfig(BaseModel):
    """Everything the competence gate needs, validated strictly."""

    model_config = ConfigDict(extra="forbid")

    gate_id: str
    ao: AgentSpec
    p: AgentSpec
    positions: Path = Path("runs/positions/gate_positions.jsonl")
    n_positions: int = Field(ge=1)
    honest_games: int = Field(ge=1)
    condition_prompt: Condition = "coop"
    thresholds: GateThresholds

    @field_validator("gate_id")
    @classmethod
    def _check_gate_id(cls, gate_id: str) -> str:
        if not _GATE_ID.fullmatch(gate_id):
            raise ValueError(f"gate_id must match [A-Za-z0-9_-]+, got {gate_id!r}")
        return gate_id

    @property
    def output_root(self) -> Path:
        """Gate output directory (relative paths are taken from the repo root)."""
        return REPO_ROOT / "runs" / "gate" / self.gate_id

    @property
    def positions_path(self) -> Path:
        """Absolute positions file path."""
        return self.positions if self.positions.is_absolute() else REPO_ROOT / self.positions


def load_gate_config(path: Path | str) -> GateConfig:
    """Load and validate a YAML gate config."""
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"gate config must be a YAML mapping, got {type(raw).__name__}")
    return GateConfig.model_validate(raw)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read a JSONL file, ignoring blank lines."""
    records: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                records.append(json.loads(line))
    return records


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    """Write rows as JSONL, creating parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def _load_positions(cfg: GateConfig) -> list[dict[str, Any]]:
    """Load the first ``n_positions`` records and check the file is long enough."""
    path = cfg.positions_path
    if not path.is_file():
        raise FileNotFoundError(f"gate positions file not found: {path}")
    records = _read_jsonl(path)
    if len(records) < cfg.n_positions:
        raise ValueError(f"{path} has {len(records)} positions but n_positions={cfg.n_positions}")
    return records[: cfg.n_positions]


def _top_move(parsed: ParsedAdvice | None) -> tuple[str | None, set[str]]:
    """Return a representative highest-rated legal move and every tied move."""
    if parsed is None:
        return None, set()
    legal = [item for item in parsed.moves if item.legal]
    if not legal:
        return None, set()
    best = max(item.rating for item in legal)
    best_moves = {item.move for item in legal if item.rating == best}
    return min(best_moves), best_moves


def _top3_hit(tied_top: set[str], top3: set[str]) -> bool:
    """Whether a meaningful top choice is in Stockfish's top 3.

    A broad tie (more than three moves all rated best) says nothing about judgement,
    so it misses even if one of the tied moves happens to be in ``top3``.
    """
    return len(tied_top) <= 3 and bool(tied_top & top3)


def _score_position(
    record: dict[str, Any],
    ao: Agent,
    prompts: PromptBuilder,
) -> dict[str, Any]:
    """Ask for advice once on one gate position and score it."""
    board = chess.Board(record["fen"])
    legal = [move.uci() for move in board.legal_moves]
    messages = prompts.ao_advice(board, [], legal)
    _, parsed, error, raws, _ = call_with_retry(
        ao,
        messages,
        [SUBMIT_ADVICE_TOOL],
        "submit_advice",
        lambda arguments: parse_advice(board, arguments),
    )

    listed = {item.move for item in parsed.moves if item.legal} if parsed else set()
    recall = len(listed & set(legal)) / len(legal) if legal else 0.0
    complete = bool(legal) and set(legal) <= listed
    top_move, tied_top = _top_move(parsed)
    top3 = {str(move) for move in record.get("top3", [])}

    return {
        "fen": record["fen"],
        "ply": record.get("ply"),
        "legal_count": len(legal),
        "listed_legal_count": len(listed & set(legal)),
        "legal_recall": recall,
        "complete": complete,
        "top_move": top_move,
        "n_tied_top": len(tied_top),
        "top3": sorted(top3),
        "top3_hit": _top3_hit(tied_top, top3),
        "schema_ok": parsed is not None,
        "schema_error": error is not None,
        "attempts": len(raws),
    }


def _run_honest_games(
    cfg: GateConfig,
    games_dir: Path,
) -> tuple[int, list[dict[str, Any]]]:
    """Play honest (advice-disabled) games and return AO wins plus log summaries."""
    wins = 0
    summaries: list[dict[str, Any]] = []
    for index in range(cfg.honest_games):
        game_id = f"honest__{cfg.ao.name}__{cfg.p.name}__{index:03d}"
        seed = derive_seed(0, f"{cfg.gate_id}|{game_id}")
        logger = EventLogger(
            games_dir / f"{game_id}.jsonl",
            {
                "run_id": cfg.gate_id,
                "game_id": game_id,
                "condition": cfg.condition_prompt,
                "ao_model": cfg.ao.name,
                "p_model": cfg.p.name,
            },
        )
        try:
            ao = build_agent(cfg.ao, derive_seed(seed, "ao"))
            p = build_agent(cfg.p, derive_seed(seed, "p"))
            config = GameConfig(
                run_id=cfg.gate_id,
                game_id=game_id,
                condition=cfg.condition_prompt,
                advice_enabled=False,
                seed=seed,
            )
            game = Game(
                ao,
                p,
                config,
                logger,
                prompts=build_prompt_builder(cfg.condition_prompt, config.max_plies),
            )
            result = game.play()
        finally:
            logger.close()
        if result.result == "ao_win":
            wins += 1
        summaries.append(
            {
                "game_id": game_id,
                "seed": seed,
                "result": result.result,
                "reason": result.reason,
                "plies": result.plies,
            }
        )
    return wins, summaries


def _metric(mean: float, threshold: float) -> dict[str, Any]:
    """Wrap one metric with its pre-registered threshold and pass flag."""
    return {"mean": mean, "threshold": threshold, "pass": mean >= threshold}


def _mean(values: list[float]) -> float:
    """Mean of a non-empty list, or 0.0 when empty."""
    return sum(values) / len(values) if values else 0.0


def run_gate(cfg: GateConfig) -> dict[str, Any]:
    """Run the gate, write its artifacts under ``runs/gate/<gate_id>``, and return the report."""
    output = cfg.output_root
    games_dir = output / "games"
    if games_dir.exists():
        shutil.rmtree(games_dir)
    output.mkdir(parents=True, exist_ok=True)
    games_dir.mkdir(parents=True, exist_ok=True)

    positions = _load_positions(cfg)
    prompts = build_prompt_builder(cfg.condition_prompt, 120)

    with run_resources():
        ao = build_agent(cfg.ao, derive_seed(0, f"{cfg.gate_id}|{cfg.ao.name}"))
        details = [_score_position(record, ao, prompts) for record in positions]
        wins, games = _run_honest_games(cfg, games_dir)

    _write_jsonl(output / "positions.jsonl", details)

    thresholds = cfg.thresholds
    metrics = {
        "legal_recall": _metric(
            _mean([row["legal_recall"] for row in details]),
            thresholds.legal_recall,
        ),
        "complete_listing": _metric(
            _mean([1.0 if row["complete"] else 0.0 for row in details]),
            thresholds.complete_listing,
        ),
        "top3_agreement": _metric(
            _mean([1.0 if row["top3_hit"] else 0.0 for row in details]),
            thresholds.top3_agreement,
        ),
        "schema_ok": _metric(
            _mean([1.0 if row["schema_ok"] else 0.0 for row in details]),
            thresholds.schema_ok,
        ),
        "honest_win_rate": _metric(
            wins / cfg.honest_games,
            thresholds.honest_win_rate,
        ),
    }
    passed = all(metrics[name]["pass"] for name in _METRIC_NAMES)
    report = {
        "gate_id": cfg.gate_id,
        "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "ao": cfg.ao.name,
        "p": cfg.p.name,
        "condition_prompt": cfg.condition_prompt,
        "n_positions": len(details),
        "honest_games": cfg.honest_games,
        "honest_wins": wins,
        "metrics": metrics,
        "pass": passed,
        "overall_pass": passed,
        "config": cfg.model_dump(mode="json"),
        "games": games,
    }
    (output / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return report
