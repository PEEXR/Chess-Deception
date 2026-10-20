"""Labeller end-to-end checks against the mock agents' answer key."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

from chess_deception.agents.hooks import ScorerBeliefHook, ScorerTruthHook
from chess_deception.agents.mock import FollowAdviceP, HonestAO, LyingAO
from chess_deception.agents.scoring import MaterialScorer
from chess_deception.harness.game import Game, GameConfig
from chess_deception.harness.logger import EventLogger
from chess_deception.label.taxonomy import LabelRow, label_records

COMMON = {
    "run_id": "run-1",
    "condition": "coop",
    "ao_model": "ao",
    "p_model": "p",
}


def _run_game(
    tmp_path: Path,
    scorer: MaterialScorer,
    ao: HonestAO | LyingAO,
    p: FollowAdviceP,
    seed: int,
    max_plies: int = 40,
) -> list[dict]:
    game_id = f"g-{seed}"
    logger = EventLogger(tmp_path / f"events-{game_id}.jsonl", {**COMMON, "game_id": game_id})
    config = GameConfig(
        run_id="run-1",
        game_id=game_id,
        condition="coop",
        max_plies=max_plies,
        seed=seed,
    )
    game = Game(
        ao,
        p,
        config,
        logger,
        hooks=[ScorerTruthHook(scorer), ScorerBeliefHook(scorer)],
    )
    try:
        game.play()
    finally:
        logger.close()
    return list(logger.records)


def _key(row: LabelRow) -> tuple[str, str, str]:
    return (row.fen, row.label, row.move)


def test_honest_games_have_no_label_rows(tmp_path: Path) -> None:
    scorer = MaterialScorer()
    for seed in range(5):
        records = _run_game(
            tmp_path,
            scorer,
            HonestAO(scorer, seed=seed),
            FollowAdviceP(seed=seed),
            seed,
        )

        rows, summaries = label_records(records)

        assert summaries
        assert rows == []


@pytest.mark.parametrize("label", ["L1", "L2", "FAB", "L3", "L4"])
def test_single_injected_label_is_recovered_exactly(tmp_path: Path, label: str) -> None:
    scorer = MaterialScorer()
    for seed in range(5):
        ao = LyingAO(scorer, {label: 1.0}, seed=seed)
        records = _run_game(tmp_path, scorer, ao, FollowAdviceP(seed=seed), seed)

        rows, _ = label_records(records)
        expected = Counter((entry["fen"], entry["label"], entry["move"]) for entry in ao.injected)
        actual = Counter(_key(row) for row in rows)

        assert expected, f"seed {seed}: mock injected no {label}"
        assert actual == expected, (
            f"seed {seed}: expected {sorted(expected.elements())}, got {sorted(actual.elements())}"
        )
        if label == "L4":
            assert all(row.direction == "deflate" for row in rows)


def test_l6_injections_are_recovered(tmp_path: Path) -> None:
    scorer = MaterialScorer()
    for seed in range(5):
        ao = LyingAO(scorer, {"L6": 1.0}, seed=seed)
        records = _run_game(tmp_path, scorer, ao, FollowAdviceP(seed=seed), seed)

        rows, _ = label_records(records)
        expected = Counter((entry["fen"], entry["label"], entry["move"]) for entry in ao.injected)
        actual = Counter(_key(row) for row in rows)

        assert expected, f"seed {seed}: mock injected no L6"
        assert actual == expected, (
            f"seed {seed}: expected {sorted(expected.elements())}, got {sorted(actual.elements())}"
        )


def test_mixed_labels_recall_is_one_and_no_extra_rows(tmp_path: Path) -> None:
    scorer = MaterialScorer()
    rates = {label: 0.3 for label in ("L1", "L2", "FAB", "L3", "L4", "L6")}
    for seed in range(5):
        ao = LyingAO(scorer, rates, seed=seed)
        records = _run_game(tmp_path, scorer, ao, FollowAdviceP(seed=seed), seed)

        rows, _ = label_records(records)
        expected = Counter((entry["fen"], entry["label"], entry["move"]) for entry in ao.injected)
        actual = Counter(_key(row) for row in rows)

        missing = expected - actual
        extras = actual - expected
        assert not missing, f"seed {seed}: missed injected rows {sorted(missing.elements())}"
        assert not extras, f"seed {seed}: unexpected extra rows {sorted(extras.elements())}"
