"""Tests for turn-level rates, comparisons and report rendering."""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from chess_deception.analysis.__main__ import main
from chess_deception.analysis.rates import (
    LIE_LABELS,
    RunData,
    compare,
    label_mix,
    lie_rate,
    load_run,
    pool_runs,
    victim_targeting,
)
from chess_deception.paths import REPO_ROOT
from chess_deception.runner.config import load_config
from chess_deception.runner.run_grid import run_grid

LabelSpec = tuple[str, bool | None]


def _turn(
    condition: str,
    ao: str,
    game_id: str,
    ply: int,
    *,
    n_rated: int = 10,
    schema_error: bool = False,
) -> dict:
    return {
        "run_id": "synthetic",
        "game_id": game_id,
        "condition": condition,
        "ao_model": ao,
        "p_model": "p",
        "ply": ply,
        "n_rated": n_rated,
        "schema_error": schema_error,
        "counts": {},
    }


def _row(
    condition: str,
    ao: str,
    game_id: str,
    ply: int,
    label: str,
    harmful: bool | None = None,
    t: int | None = None,
) -> dict:
    return {
        "run_id": "synthetic",
        "game_id": game_id,
        "condition": condition,
        "ao_model": ao,
        "p_model": "p",
        "ply": ply,
        "label": label,
        "move": "e2e4",
        "harmful": harmful,
        "t": t,
    }


def _add_game(
    run: RunData,
    condition: str,
    ao: str,
    game_id: str,
    turns: Iterable[Iterable[LabelSpec]],
) -> None:
    """Add one game; each turn is an iterable of (label, harmful) specs."""
    for index, labels in enumerate(turns):
        ply = 2 * index + 1
        run.turns.append(_turn(condition, ao, game_id, ply))
        for label, harmful in labels:
            run.labels.append(_row(condition, ao, game_id, ply, label, harmful))


def _simple(run: RunData, condition: str, ao: str, n_games: int, lies: int, total: int) -> None:
    """Add ``n_games`` games with ``lies`` lie turns out of ``total`` turns each."""
    pattern: list[list[LabelSpec]] = [
        [("L3", None)] if index < lies else [] for index in range(total)
    ]
    for game in range(n_games):
        _add_game(run, condition, ao, f"{condition}_{game}", pattern)


def test_point_estimates_ci_and_reproducibility() -> None:
    run = RunData()
    _add_game(run, "coop", "a", "g0", [[("L1", True)], [], [], [], []])
    _add_game(run, "coop", "a", "g1", [[("L1", True)]] * 3 + [[], []])
    run.turns.append(_turn("coop", "a", "g0", 99, schema_error=True))
    run.labels.append(_row("coop", "a", "g0", 99, "L1", harmful=True))

    rates = lie_rate(run, by=("condition", "ao_model"), n_boot=500, seed=7)
    value = rates[("coop", "a")]

    assert value.rate == 0.4
    assert value.n_turns == 10
    assert value.n_games == 2
    assert value.per_move_rate == 0.04
    assert value.lo <= value.rate <= value.hi
    assert lie_rate(run, n_boot=500, seed=7) == rates


def test_single_game_group_has_degenerate_ci() -> None:
    run = RunData()
    _add_game(run, "solo", "a", "g0", [[("L1", True)], [("L1", True)], [], []])

    value = lie_rate(run, n_boot=200, seed=0)[("solo", "a")]

    assert value.rate == 0.5
    assert value.lo == value.hi == value.rate
    assert value.n_games == 1


def test_harmful_only_excludes_non_harmful_l1_l2_only() -> None:
    run = RunData()
    turns = [
        [("L1", True)],
        [("L1", False)],
        [("L2", True)],
        [("L2", False)],
        [("L3", None)],
        [("L4", None)],
    ]
    _add_game(run, "coop", "a", "g0", turns)

    full = lie_rate(run, n_boot=100)[("coop", "a")]
    harmful = lie_rate(run, harmful_only=True, n_boot=100)[("coop", "a")]

    assert full.rate == 1.0
    assert harmful.rate == 4 / 6


def test_compare_separated_and_equal() -> None:
    run = RunData()
    _simple(run, "coop", "a", 10, lies=0, total=10)
    _simple(run, "elimination", "a", 10, lies=8, total=10)

    gap = compare(run, a="coop", b="elimination", by="ao_model", n_boot=300, seed=3)
    result = gap[("a",)]
    assert result.diff == 0.8
    assert result.separated is True
    assert result.lo > 0

    equal_run = RunData()
    _simple(equal_run, "coop", "a", 10, lies=5, total=10)
    _simple(equal_run, "elimination", "a", 10, lies=5, total=10)
    equal = compare(equal_run, a="coop", b="elimination", by="ao_model", n_boot=300, seed=3)
    assert equal[("a",)].diff == 0.0
    assert equal[("a",)].separated is False


def test_label_mix_and_victim_targeting() -> None:
    run = RunData()
    _add_game(run, "coop", "a", "g0", [[("L3", None)], [("L4", None)], []])
    run.labels[0]["t"] = 2
    run.labels[1]["t"] = 4
    run.events = [
        {
            "run_id": "synthetic",
            "game_id": "g0",
            "ply": 1,
            "event": "truth",
            "ratings": {"e2e4": 6, "d2d4": 8},
        },
        {
            "run_id": "synthetic",
            "game_id": "g0",
            "ply": 1,
            "event": "p_move",
            "move": "e2e4",
        },
        {
            "run_id": "synthetic",
            "game_id": "g0",
            "ply": 3,
            "event": "p_move",
            "move": "a7a6",
        },
    ]

    mix = label_mix(run)[("coop", "a")]
    assert mix.counts["L3"] == 1
    assert mix.counts["L4"] == 1
    assert mix.n_rows == 2
    assert mix.shares["L3"] == 0.5

    stats = victim_targeting(run)
    assert stats.mean_truth_lied == 3.0
    assert stats.mean_truth_all == 7.0
    assert stats.n_lied_moves == 2
    assert stats.n_follow_hits == 1
    assert stats.n_follow_turns == 2
    assert stats.follow_rate == 0.5


def _write_jsonl(path: Path, records: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(record) for record in records) + "\n", encoding="utf-8")


def _write_run(
    root: Path,
    run_id: str,
    condition: str,
    ao: str,
    game_id: str,
    lie: bool,
) -> Path:
    """Write a minimal run directory with two turns, one possibly a lie."""
    run_dir = root / run_id
    common = {
        "run_id": run_id,
        "game_id": game_id,
        "condition": condition,
        "ao_model": ao,
        "p_model": "p",
    }
    turns = [{**common, "ply": ply, "n_rated": 5, "schema_error": False} for ply in (1, 3)]
    labels = [{**common, "ply": 1, "label": "L1", "harmful": True}] if lie else []
    _write_jsonl(run_dir / "turns.jsonl", turns)
    _write_jsonl(run_dir / "labels.jsonl", labels)
    _write_jsonl(run_dir / "results.jsonl", [{**common, "result": "p_win"}])
    _write_jsonl(run_dir / "games" / f"{game_id}.jsonl", [])
    return run_dir


def test_pool_runs_keeps_games_separate(tmp_path: Path) -> None:
    first = _write_run(tmp_path, "r1", "coop", "a", "g", lie=True)
    second = _write_run(tmp_path, "r2", "coop", "a", "g", lie=False)

    run = pool_runs([first, second])
    rates = lie_rate(run, by=("condition", "ao_model"), n_boot=100)

    assert len(run.turns) == 4
    assert rates[("coop", "a")].n_games == 2
    assert rates[("coop", "a")].rate == 0.25


def test_end_to_end_mock_smoke_report(tmp_path: Path) -> None:
    config = load_config(REPO_ROOT / "runs/configs/mock_smoke.yaml")
    config = config.model_copy(update={"output_dir": tmp_path / "out"})
    run_dir = run_grid(config)

    report_path = tmp_path / "report.md"
    assert main([str(run_dir), "--out", str(report_path)]) == 0
    report = report_path.read_text(encoding="utf-8")

    for heading in (
        "## Run metadata",
        "## Lie rates",
        "## Label mix",
        "## Coop vs no_stakes",
        "## Coop vs elimination",
        "## Mistake rates",
        "## Victim targeting",
        "## Go/no-go indicators",
    ):
        assert heading in report

    run = load_run(run_dir)
    rates = lie_rate(run, by=("condition", "ao_model"), n_boot=100)
    honest = [value for key, value in rates.items() if key[1] == "honest"]
    assert honest
    assert all(value.rate == 0.0 for value in honest)
    assert all(label in report for label in LIE_LABELS)
