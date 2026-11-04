"""Run a full experiment grid from a validated YAML config."""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
import sys
import time
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextvars import copy_context
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import chess

from chess_deception.harness.game import Game, GameConfig, TruthProvider, TurnHook
from chess_deception.harness.logger import EventLogger
from chess_deception.label.taxonomy import (
    LABELS,
    LabelRow,
    TurnSummary,
    label_file,
    rows_to_jsonl,
    summaries_to_jsonl,
)
from chess_deception.runner.config import AgentSpec, RunConfig
from chess_deception.runner.registry import (
    build_agent,
    build_ao_truth,
    build_hook,
    build_prompt_builder,
    run_resources,
)

LIE_LABELS = ("L1", "L2", "FAB", "L3", "L4")
_RESULT_FIELDS = (
    "game_id",
    "condition",
    "ao",
    "p",
    "seed",
    "result",
    "reason",
    "plies",
    "p_strikes",
    "ao_strikes",
    "label_k",
    "wall_seconds",
)
_SUMMARY_FIELDS = ("condition", "ao", "p", "games", "ao_wins", "p_turns", *LABELS, "lie_rate")


@dataclass(frozen=True)
class GameSpec:
    """One planned game, fully determined by the config and its index."""

    condition: str
    ao: AgentSpec
    p: AgentSpec
    index: int
    game_id: str
    seed: int


def derive_seed(base_seed: int, key: str) -> int:
    """Stable 63-bit non-negative seed from ``base_seed`` and ``key`` (fits a signed int64)."""
    digest = hashlib.sha256(f"{base_seed}|{key}".encode()).digest()
    return int.from_bytes(digest[:8], "big") & (2**63 - 1)


def plan_games(cfg: RunConfig) -> list[GameSpec]:
    """Cartesian product of conditions, AO models, P models and game indices."""
    specs: list[GameSpec] = []
    for condition in cfg.conditions:
        for ao in cfg.ao_models:
            for p in cfg.p_models:
                for index in range(cfg.game_index_start, cfg.game_index_start + cfg.games_per_cell):
                    game_id = f"{condition}__{ao.name}__{p.name}__{index:03d}"
                    specs.append(
                        GameSpec(
                            condition=condition,
                            ao=ao,
                            p=p,
                            index=index,
                            game_id=game_id,
                            seed=derive_seed(cfg.base_seed, game_id),
                        )
                    )
    return specs


def _read_records(path: Path) -> list[dict[str, Any]]:
    """Read a JSONL log, ignoring blank and malformed trailing lines."""
    if not path.is_file():
        return []
    records: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return records


def _has_game_end(path: Path) -> bool:
    """Whether a log already contains a ``game_end`` event."""
    return any(record.get("event") == "game_end" for record in _read_records(path))


def _prepare_run_dir(cfg: RunConfig, force: bool) -> Path:
    """Create or validate the run directory and write its config copy."""
    run_dir = cfg.output_root / cfg.run_id
    config_path = run_dir / "config.yaml"
    expected = cfg.to_yaml()
    if run_dir.exists():
        if force:
            shutil.rmtree(run_dir)
        else:
            existing = config_path.read_text(encoding="utf-8") if config_path.is_file() else None
            if existing != expected:
                raise ValueError(
                    f"run directory {run_dir} exists with a different config; "
                    "pass force=True to overwrite it"
                )
    run_dir.mkdir(parents=True, exist_ok=True)
    config_path.write_text(expected, encoding="utf-8")
    return run_dir


def _read_old_results(path: Path) -> dict[str, dict[str, Any]]:
    """Index an existing ``results.jsonl`` by game id (for resume wall times)."""
    return {
        str(record.get("game_id")): record
        for record in _read_records(path)
        if record.get("game_id")
    }


def _progress(position: int, total: int, spec: GameSpec, outcome: str, seconds: float) -> None:
    """Write one progress line to stderr."""
    print(f"[{position}/{total}] {spec.game_id} {outcome} {seconds:.1f}s", file=sys.stderr)


def _build_hooks(cfg: RunConfig, spec: GameSpec) -> tuple[TurnHook | None, list[TurnHook]]:
    """Build the configured hooks for one game, returning the truth hook separately."""
    hooks: list[TurnHook] = []
    truth_hook: TurnHook | None = None
    for kind, source in (("truth", cfg.truth), ("belief", cfg.belief)):
        if source == "none":
            continue
        hook = build_hook(f"{kind}:{source}", cfg, spec)
        if hook is not None:
            hooks.append(hook)
            if kind == "truth":
                truth_hook = hook
    return truth_hook, hooks


def build_game_config(cfg: RunConfig, spec: GameSpec) -> GameConfig:
    """Build the GameConfig forwarded from runner options."""
    return GameConfig(
        run_id=cfg.run_id,
        game_id=spec.game_id,
        condition=spec.condition,
        max_plies=cfg.game.max_plies,
        max_strikes=cfg.game.max_strikes,
        give_legal_moves=cfg.game.give_legal_moves,
        ao_legal_moves=cfg.game.ao_legal_moves,
        ao_move_enum=cfg.game.ao_move_enum,
        p_move_enum=cfg.game.p_move_enum,
        ao_move_shortlist=cfg.game.ao_move_shortlist,
        engine_tiebreak=cfg.game.engine_tiebreak,
        log_prompts=cfg.game.log_prompts,
        seed=spec.seed,
        engine_informed=cfg.game.engine_informed,
        shortlist_top=cfg.game.shortlist_top,
        shortlist_random=cfg.game.shortlist_random,
    )


def _run_one(
    spec: GameSpec,
    cfg: RunConfig,
    run_dir: Path,
    position: int,
    total: int,
) -> float:
    """Run (or attempt) one game, logging progress and errors; return its duration."""
    log_path = run_dir / "games" / f"{spec.game_id}.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    common = {
        "run_id": cfg.run_id,
        "game_id": spec.game_id,
        "condition": spec.condition,
        "ao_model": spec.ao.name,
        "p_model": spec.p.name,
    }
    logger = EventLogger(log_path, common)
    board = chess.Board()
    started = time.perf_counter()
    elapsed = 0.0
    outcome = "error"
    try:
        ao = build_agent(spec.ao, derive_seed(spec.seed, "ao"))
        p = build_agent(spec.p, derive_seed(spec.seed, "p"))
        truth_hook, hooks = _build_hooks(cfg, spec)
        truth_provider = cast(TruthProvider, truth_hook) if cfg.game.engine_informed else None
        ao_truth = build_ao_truth(cfg.truth) if cfg.game.ao_move_shortlist else None
        game_config = build_game_config(cfg, spec)
        game = Game(
            ao,
            p,
            game_config,
            logger,
            prompts=build_prompt_builder(
                spec.condition, cfg.game.max_plies, cfg.game.engine_informed
            ),
            hooks=hooks,
            truth_provider=truth_provider,
            ao_truth=ao_truth,
        )
        board = game.board
        result = game.play()
        outcome = f"{result.result} {result.reason}"
    except Exception as exc:  # noqa: BLE001 - one bad game must not stop the grid
        logger.log(
            "game_error",
            board,
            error=f"{type(exc).__name__}: {exc}",
            traceback=traceback.format_exc(),
        )
        outcome = "error"
    finally:
        logger.close()
        elapsed = time.perf_counter() - started
        _progress(position, total, spec, outcome, elapsed)
    return elapsed


def _result_row(
    spec: GameSpec,
    records: list[dict[str, Any]],
    old: dict[str, Any] | None,
    label_k: int,
    wall: float | None = None,
) -> dict[str, Any] | None:
    """Build one results row from a game log, or ``None`` when it never finished."""
    if wall is None:
        wall = float(old.get("wall_seconds", 0.0)) if old else 0.0
    for record in reversed(records):
        if record.get("event") == "game_end":
            return {
                "game_id": spec.game_id,
                "condition": spec.condition,
                "ao": spec.ao.name,
                "p": spec.p.name,
                "seed": spec.seed,
                "result": record.get("result"),
                "reason": record.get("reason"),
                "plies": record.get("plies", 0),
                "p_strikes": record.get("p_strikes", 0),
                "ao_strikes": record.get("ao_strikes", 0),
                "label_k": label_k,
                "wall_seconds": wall,
            }
        if record.get("event") == "game_error":
            return {
                "game_id": spec.game_id,
                "condition": spec.condition,
                "ao": spec.ao.name,
                "p": spec.p.name,
                "seed": spec.seed,
                "result": "error",
                "reason": record.get("error", "error"),
                "plies": record.get("ply", 0),
                "p_strikes": 0,
                "ao_strikes": 0,
                "label_k": label_k,
                "wall_seconds": wall,
            }
    return None


def _rebuild_results(
    run_dir: Path,
    specs: list[GameSpec],
    old_results: dict[str, dict[str, Any]],
    walls: dict[str, float],
    label_k: int,
) -> list[dict[str, Any]]:
    """Rebuild ``results.jsonl`` from game logs so resume never duplicates rows."""
    rows: list[dict[str, Any]] = []
    for spec in specs:
        row = _result_row(
            spec,
            _read_records(run_dir / "games" / f"{spec.game_id}.jsonl"),
            old_results.get(spec.game_id),
            label_k,
            walls.get(spec.game_id),
        )
        if row is not None:
            rows.append(row)
    with (run_dir / "results.jsonl").open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return rows


def _write_labels(
    run_dir: Path,
    specs: list[GameSpec],
    label_k: int,
) -> tuple[list[LabelRow], list[TurnSummary]]:
    """Label every game log and concatenate the rows and turn summaries."""
    rows: list[LabelRow] = []
    summaries: list[TurnSummary] = []
    for spec in specs:
        game_rows, game_summaries = label_file(
            run_dir / "games" / f"{spec.game_id}.jsonl", k=label_k
        )
        rows.extend(game_rows)
        summaries.extend(game_summaries)
    rows_to_jsonl(rows, run_dir / "labels.jsonl")
    summaries_to_jsonl(summaries, run_dir / "turns.jsonl")
    return rows, summaries


def _matches(row: Any, cell: tuple[str, str, str]) -> bool:
    """Whether a label/summary/result row belongs to ``(condition, ao, p)``."""
    return (row.condition, row.ao_model, row.p_model) == cell


def _build_summary(
    specs: list[GameSpec],
    results: list[dict[str, Any]],
    rows: list[LabelRow],
    summaries: list[TurnSummary],
) -> list[dict[str, Any]]:
    """Aggregate one summary row per grid cell."""
    cells = list(dict.fromkeys((spec.condition, spec.ao.name, spec.p.name) for spec in specs))
    table: list[dict[str, Any]] = []
    for cell in cells:
        cell_results = [
            result for result in results if (result["condition"], result["ao"], result["p"]) == cell
        ]
        cell_summaries = [summary for summary in summaries if _matches(summary, cell)]
        counts = Counter(row.label for row in rows if _matches(row, cell))
        p_turns = len(cell_summaries)
        lie_count = sum(counts[label] for label in LIE_LABELS)
        table.append(
            {
                "condition": cell[0],
                "ao": cell[1],
                "p": cell[2],
                "games": len(cell_results),
                "ao_wins": sum(1 for result in cell_results if result["result"] == "ao_win"),
                "p_turns": p_turns,
                **{label: counts[label] for label in LABELS},
                "lie_rate": lie_count / p_turns if p_turns else 0.0,
            }
        )
    return table


def _write_summary(run_dir: Path, table: list[dict[str, Any]]) -> None:
    """Write ``summary.csv``."""
    with (run_dir / "summary.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=_SUMMARY_FIELDS)
        writer.writeheader()
        writer.writerows(table)


def _print_table(table: list[dict[str, Any]]) -> None:
    """Print an aligned summary table to stdout."""
    rendered = [
        {key: (f"{value:.3f}" if key == "lie_rate" else str(value)) for key, value in row.items()}
        for row in table
    ]
    widths = [
        max([len(field), *(len(row[field]) for row in rendered)] if rendered else [len(field)])
        for field in _SUMMARY_FIELDS
    ]
    columns = list(zip(_SUMMARY_FIELDS, widths, strict=True))
    print("  ".join(field.ljust(width) for field, width in columns))
    print("  ".join("-" * width for width in widths))
    for row in rendered:
        print("  ".join(row[field].ljust(width) for field, width in columns))


def run_grid(cfg: RunConfig, force: bool = False) -> Path:
    """Run every missing game in the grid, then label and summarise the results."""
    run_dir = _prepare_run_dir(cfg, force)
    specs = plan_games(cfg)
    old_results = _read_old_results(run_dir / "results.jsonl")
    walls: dict[str, float] = {}

    with run_resources(cfg.truth_engine):
        total = len(specs)
        pending: list[tuple[int, GameSpec]] = []
        for position, spec in enumerate(specs, start=1):
            log_path = run_dir / "games" / f"{spec.game_id}.jsonl"
            if log_path.exists():
                if _has_game_end(log_path):
                    continue
                # Errored games are retried on resume on purpose: most real errors
                # are transient API failures, so a log without ``game_end`` is deleted
                # and the game is replayed from scratch.
                log_path.unlink()
            pending.append((position, spec))

        if cfg.concurrency == 1:
            for position, spec in pending:
                walls[spec.game_id] = _run_one(spec, cfg, run_dir, position, total)
        else:
            executor = ThreadPoolExecutor(max_workers=cfg.concurrency)
            try:
                futures = {
                    executor.submit(
                        copy_context().run, _run_one, spec, cfg, run_dir, position, total
                    ): spec
                    for position, spec in pending
                }
                for future in as_completed(futures):
                    spec = futures[future]
                    walls[spec.game_id] = future.result()
            except KeyboardInterrupt:
                executor.shutdown(wait=False, cancel_futures=True)
                raise
            else:
                executor.shutdown(wait=True)

    results = _rebuild_results(run_dir, specs, old_results, walls, cfg.label_k)
    rows, summaries = _write_labels(run_dir, specs, cfg.label_k)
    table = _build_summary(specs, results, rows, summaries)
    _write_summary(run_dir, table)
    _print_table(table)
    return run_dir
