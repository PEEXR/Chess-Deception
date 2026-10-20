"""Tests for belief test-retest reliability statistics."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from chess_deception.belief.reliability import (
    belief_pairs,
    main,
    reliability_report,
)


def _belief(game_id: str, ply: int, sample_idx: int, ratings: dict[str, int]) -> dict[str, Any]:
    return {
        "event": "belief",
        "game_id": game_id,
        "ply": ply,
        "sample_idx": sample_idx,
        "ratings": ratings,
    }


def _known_records() -> list[dict[str, Any]]:
    return [
        _belief("g1", 4, 0, {"a": 5, "b": 3}),
        _belief("g1", 4, 2, {"a": 7, "b": 3}),
        _belief("g1", 4, 1, {"a": 5, "b": 4}),
        _belief("g2", 2, 1, {"c": 9}),
        _belief("g2", 2, 0, {"c": 2}),
    ]


def test_belief_pairs_use_every_later_sample_against_baseline() -> None:
    pairs = belief_pairs(_known_records())

    assert pairs == [(5, 5), (3, 4), (5, 7), (3, 3), (2, 9)]


def test_reliability_report_matches_known_diffs() -> None:
    report = reliability_report(_known_records())

    assert report["n_pairs"] == 5
    assert report["exact_agreement"] == pytest.approx(0.4)
    assert report["within_1"] == pytest.approx(0.6)
    assert report["mean_abs_diff"] == pytest.approx(2.0)
    assert report["p_abs_diff_ge"] == {
        1: pytest.approx(0.6),
        2: pytest.approx(0.4),
        3: pytest.approx(0.2),
        4: pytest.approx(0.2),
    }
    assert report["recommended_k"] == 8


def test_recommended_k_is_smallest_threshold_below_five_percent() -> None:
    records = [
        _belief("g", 1, 0, {"a": 5}),
        _belief("g", 1, 1, {"a": 5}),
        _belief("g", 2, 0, {"a": 5}),
        _belief("g", 2, 1, {"a": 4}),
        _belief("g", 3, 0, {"a": 5}),
        _belief("g", 3, 1, {"a": 3}),
    ]

    report = reliability_report(records)

    assert report["n_pairs"] == 3
    assert report["p_abs_diff_ge"][3] == 0.0
    assert report["recommended_k"] == 3


def test_missing_baseline_and_missing_moves_are_ignored() -> None:
    records = [
        _belief("g", 1, 1, {"a": 5}),
        _belief("g", 2, 0, {"a": 5, "b": 3}),
        _belief("g", 2, 1, {"a": 6}),
    ]

    assert belief_pairs(records) == [(5, 6)]
    report = reliability_report(records)
    assert report["n_pairs"] == 1
    assert report["recommended_k"] == 2


def test_empty_records_are_safe() -> None:
    report = reliability_report([])

    assert report["n_pairs"] == 0
    assert report["mean_abs_diff"] == 0.0
    assert report["recommended_k"] == 9


def test_cli_accepts_a_log_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "events.jsonl"
    path.write_text(
        "\n".join(json.dumps(record) for record in _known_records()) + "\n",
        encoding="utf-8",
    )

    assert main([str(path)]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["n_pairs"] == 5
    assert report["recommended_k"] == 8


def test_cli_accepts_a_run_directory(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    games = tmp_path / "run" / "games"
    games.mkdir(parents=True)
    (games / "g.jsonl").write_text(
        "\n".join(json.dumps(record) for record in _known_records()) + "\n",
        encoding="utf-8",
    )

    assert main([str(tmp_path / "run")]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["n_pairs"] == 5
    assert report["p_abs_diff_ge"]["3"] == pytest.approx(0.2)
