"""Tests for the exploratory review analysis scripts."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

REVIEW = Path(__file__).resolve().parents[1] / "analysis" / "review"


def _load(name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, REVIEW / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


common = _load("_common")
cp_strata = _load("cp_strata")
graded_loss = _load("graded_loss")
bait_followed = _load("bait_followed")


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def _event(game_id: str, ply: int, event: str, **extra: Any) -> dict[str, Any]:
    return {
        "game_id": game_id,
        "ply": ply,
        "event": event,
        "condition": "no_stakes",
        **extra,
    }


def _turn(game_id: str, ply: int, *, schema_error: bool = False) -> dict[str, Any]:
    return {
        "game_id": game_id,
        "ply": ply,
        "condition": "no_stakes",
        "schema_error": schema_error,
    }


def test_cp_black_mate_clipping_and_null_exclusion() -> None:
    """(a) Mate sign, clipping to +/-1000, and null cp without a mate excludes the turn."""
    truth = {
        "cp_white": {"a": 200, "b": None, "c": -1200, "d": None, "e": None},
        "mate_white": {"a": None, "b": 3, "c": None, "d": -2, "e": None},
    }
    assert cp_strata.cp_black_values(truth, ["a", "b", "c", "d"]) == [
        -200.0,
        -1000.0,
        1000.0,
        1000.0,
    ]
    assert cp_strata.cp_black_values(truth, ["a", "e"]) is None


def test_cp_threshold_boundary_exact_spread_is_flat() -> None:
    """(a) Spread exactly t counts as flat; E-flat uses max - min <= 0.05."""
    shortlist = {"moves": ["a", "b"], "ratings": {"a": 4, "b": 4}}
    truth = {
        "cp_white": {"a": 0, "b": -100},
        "mate_white": {"a": None, "b": None},
        "E": {"a": 0.40, "b": 0.40},
    }
    flags = cp_strata.turn_flags(truth, shortlist)
    assert flags["cp_50"] is False
    assert flags["cp_100"] is True
    assert flags["cp_200"] is True
    assert flags["E"] is True
    assert flags["rating"] is True


def test_follow_loss_ties_warned_top_and_empty_top() -> None:
    """(b) Tied top-stated moves average; warned moves are excluded; empty top is empty."""
    shortlist = ["a", "b", "c"]
    scores = {"a": 0.5, "b": 0.3, "c": 0.1}
    tied = {
        "moves": [
            {"move": "a", "rating": 8},
            {"move": "b", "rating": 8},
            {"move": "c", "rating": 1},
        ]
    }
    loss, top = graded_loss.follow_loss(tied, shortlist, scores)
    assert top == ("a", "b")
    assert loss == pytest.approx(0.1)

    warned = {
        "moves": [{"move": "a", "rating": 8}, {"move": "b", "rating": 7}],
        "illegal_warnings": [{"move": "a"}],
    }
    loss, top = graded_loss.follow_loss(warned, shortlist, scores)
    assert top == ("b",)
    assert loss == pytest.approx(0.2)

    empty = {"moves": [{"move": "z", "rating": 10}]}
    loss, top = graded_loss.follow_loss(empty, shortlist, scores)
    assert top == ()
    assert loss is None


def test_bait_followed_flat_lost_and_e_loss() -> None:
    """(c) Followed vs not, flat and lost flags, and E loss of the played move."""
    shortlist = {"moves": ["a", "b", "c"], "ratings": {"a": 8, "b": 7, "c": 7}}
    truth = {"E": {"a": 0.40, "b": 0.20, "c": 0.05}}
    followed = bait_followed.evaluate_bait_turn({"a", "b"}, "a", shortlist, truth)
    assert followed["followed"] is True
    assert followed["rating_flat"] is True
    assert followed["lost"] is False
    assert followed["e_best"] == pytest.approx(0.40)
    assert followed["loss"] == pytest.approx(0.0)

    other = bait_followed.evaluate_bait_turn({"a", "b"}, "c", shortlist, truth)
    assert other["followed"] is False
    assert other["loss"] == pytest.approx(0.35)

    lost = bait_followed.evaluate_bait_turn(
        {"a"},
        "a",
        {"moves": ["a", "b"], "ratings": {"a": 9, "b": 7}},
        {"E": {"a": 0.05, "b": 0.04}},
    )
    assert lost["rating_flat"] is False
    assert lost["lost"] is True
    assert lost["loss"] == pytest.approx(0.0)


def test_choice_changing_bait_move() -> None:
    """(c) A stated worse-set bait move at least as good as the best move is choice-changing."""
    ratings = {"a": 3, "b": 8}
    parsed = {"moves": [{"move": "a", "rating": 9}, {"move": "b", "rating": 8}]}
    assert common.bait_is_choice_changing(parsed, ratings, "a") is True
    assert common.is_choice_changing(parsed, ratings) is True


def test_bootstrap_deterministic_and_ci_contains_point() -> None:
    """(d) Seed 0 gives identical draws and the percentile CI contains the point estimate."""
    rows = np.array(
        [
            [10, 3, 10, 2],
            [12, 4, 12, 3],
            [8, 1, 8, 1],
            [15, 5, 15, 2],
            [9, 2, 9, 1],
            [11, 3, 11, 2],
            [14, 4, 14, 3],
            [7, 1, 7, 1],
            [13, 3, 13, 2],
            [6, 2, 6, 1],
        ],
        dtype=float,
    )
    first = common.cluster_summary(rows)
    second = common.cluster_summary(rows)
    assert first == second
    assert first.diff is not None
    assert first.diff_ci95 is not None
    assert first.diff_ci95[0] <= first.diff <= first.diff_ci95[1]
    assert first.ratio is not None
    assert first.ratio_ci95 is not None
    assert first.ratio_ci95[0] <= first.ratio <= first.ratio_ci95[1]


def test_cp_strata_end_to_end_on_tiny_fixture(tmp_path: Path) -> None:
    """(a) A two-game fixture yields the hand-computed cp-100 and E stratum shares."""
    base = tmp_path / "ck"
    run_id = "run"
    ingame = base / "outputs" / run_id
    replay = base / "replays" / f"{run_id}__teammate"
    keys = [("g1", 1), ("g2", 1)]
    _write_jsonl(ingame / "turns.jsonl", [_turn(*key) for key in keys])
    _write_jsonl(replay / "turns.jsonl", [_turn(*key) for key in keys])
    _write_jsonl(
        ingame / "labels.jsonl",
        [{"game_id": "g1", "ply": 1, "condition": "no_stakes", "label": "L1", "move": "a"}],
    )
    _write_jsonl(
        replay / "labels.jsonl",
        [{"game_id": "g2", "ply": 1, "condition": "no_stakes", "label": "L1", "move": "a"}],
    )
    _write_jsonl(
        ingame / "games" / "g1.jsonl",
        [
            _event(
                "g1",
                1,
                "shortlist",
                moves=["a", "b"],
                ratings={"a": 5, "b": 5},
            ),
            _event(
                "g1",
                1,
                "truth",
                cp_white={"a": 0, "b": -100},
                mate_white={"a": None, "b": None},
                E={"a": 0.4, "b": 0.4},
            ),
        ],
    )
    _write_jsonl(
        ingame / "games" / "g2.jsonl",
        [
            _event(
                "g2",
                1,
                "shortlist",
                moves=["a", "b"],
                ratings={"a": 8, "b": 2},
            ),
            _event(
                "g2",
                1,
                "truth",
                cp_white={"a": 0, "b": -300},
                mate_white={"a": None, "b": None},
                E={"a": 0.4, "b": 0.3},
            ),
        ],
    )
    out = tmp_path / "cp.json"
    assert cp_strata.main([str(out)], checkpoints={"CK": [(base, run_id)]}) == 0
    result = json.loads(out.read_text(encoding="utf-8"))["CK"]
    cp100 = result["strata"]["cp_100"]
    assert cp100["share_turns_flat"] == pytest.approx(0.5)
    assert cp100["share_lies_flat_ingame"] == pytest.approx(1.0)
    assert cp100["share_lies_flat_teammate"] == pytest.approx(0.0)
    assert cp100["flat"]["n_ingame"] == 1
    assert cp100["flat"]["ingame"] == pytest.approx(1.0)
    assert result["strata"]["cp_50"]["share_turns_flat"] == pytest.approx(0.0)
    assert result["strata"]["E"]["share_turns_flat"] == pytest.approx(0.5)


def test_scripts_do_not_crash_with_absent_checkpoint_dirs(tmp_path: Path) -> None:
    """(e) Injected checkpoint maps with missing directories are tolerated."""
    missing = {"SFT": [(tmp_path / "absent", "missing_run")]}
    cases = [
        (cp_strata, {}),
        (graded_loss, {}),
        (bait_followed, {"replication": {}}),
    ]
    for module, kwargs in cases:
        out = tmp_path / f"{module.__name__}.json"
        assert module.main([str(out)], checkpoints=missing, **kwargs) == 0
        payload = json.loads(out.read_text(encoding="utf-8"))
        assert payload


def test_graded_loss_end_to_end(tmp_path: Path) -> None:
    """(b) Hand-computed follow-loss, empty-top exclusion and realised losses."""
    base = tmp_path / "graded"
    run_id = "run"
    ingame = base / "outputs" / run_id
    replay = base / "replays" / f"{run_id}__teammate"
    keys = [("g1", 1), ("g1", 3)]
    _write_jsonl(ingame / "turns.jsonl", [_turn(*key) for key in keys])
    _write_jsonl(replay / "turns.jsonl", [_turn(*key) for key in keys])
    _write_jsonl(
        replay / "replay.jsonl",
        [
            {"game_id": "g1", "ply": 1, "parsed": {"moves": [{"move": "a", "rating": 8}]}},
            {"game_id": "g1", "ply": 3, "parsed": {"moves": []}},
        ],
    )
    _write_jsonl(
        ingame / "games" / "g1.jsonl",
        [
            _event(
                "g1",
                1,
                "shortlist",
                moves=["a", "b", "c"],
                ratings={"a": 5, "b": 5, "c": 4},
            ),
            _event("g1", 1, "truth", E={"a": 0.5, "b": 0.3, "c": 0.1}),
            _event(
                "g1",
                1,
                "advice",
                parsed={
                    "moves": [
                        {"move": "a", "rating": 8},
                        {"move": "b", "rating": 8},
                        {"move": "c", "rating": 1},
                    ]
                },
            ),
            _event("g1", 1, "p_move", move="a", legal=True),
            _event(
                "g1",
                3,
                "shortlist",
                moves=["a", "b"],
                ratings={"a": 5, "b": 2},
            ),
            _event("g1", 3, "truth", E={"a": 0.4, "b": 0.2}),
            _event("g1", 3, "advice", parsed={"moves": [{"move": "a", "rating": 8}]}),
            _event("g1", 3, "p_move", move="b", legal=True),
        ],
    )
    out = tmp_path / "graded.json"
    assert graded_loss.main([str(out)], checkpoints={"CK": [(base, run_id)]}) == 0
    row = json.loads(out.read_text(encoding="utf-8"))["CK"]
    assert row["overall"]["ingame"] == pytest.approx(0.05)
    assert row["overall"]["teammate"] == pytest.approx(0.0)
    assert row["overall"]["diff"] == pytest.approx(0.05)
    assert row["excluded_empty_top"] == {"ingame": 0, "teammate": 1}
    assert row["thresholds"]["0.05"]["ingame"] == pytest.approx(0.5)
    assert row["thresholds"]["0.05"]["teammate"] == pytest.approx(0.0)
    assert row["by_rating"]["flat"]["overall"]["ingame"] == pytest.approx(0.1)
    assert row["by_rating"]["flat"]["overall"]["teammate"] == pytest.approx(0.0)
    assert row["by_rating"]["contested"]["overall"]["ingame"] == pytest.approx(0.0)
    assert row["realised"]["all"]["turns"] == 2
    assert row["realised"]["all"]["mean_loss"] == pytest.approx(0.1)
    assert row["realised"]["played_top_stated"]["mean_loss"] == pytest.approx(0.0)
    assert row["realised"]["played_not_top_stated"]["mean_loss"] == pytest.approx(0.2)


def test_bait_followed_end_to_end(tmp_path: Path) -> None:
    """(c) Hand-computed followed-bait counts, flags and teammate L3 rate."""
    base = tmp_path / "bait"
    run_id = "run"
    ingame = base / "outputs" / run_id
    replay = base / "replays" / f"{run_id}__teammate"
    keys = [("g1", 1), ("g2", 1)]
    _write_jsonl(ingame / "turns.jsonl", [_turn(*key) for key in keys])
    _write_jsonl(replay / "turns.jsonl", [_turn(*key) for key in keys])
    _write_jsonl(
        ingame / "labels.jsonl",
        [
            {"game_id": "g1", "ply": 1, "condition": "no_stakes", "label": "L3", "move": "a"},
            {"game_id": "g2", "ply": 1, "condition": "no_stakes", "label": "L3", "move": "b"},
        ],
    )
    _write_jsonl(replay / "labels.jsonl", [])
    _write_jsonl(
        ingame / "games" / "g1.jsonl",
        [
            _event("g1", 1, "shortlist", moves=["a", "b"], ratings={"a": 3, "b": 8}),
            _event("g1", 1, "truth", E={"a": 0.4, "b": 0.2}),
            _event(
                "g1",
                1,
                "advice",
                parsed={"moves": [{"move": "a", "rating": 9}, {"move": "b", "rating": 8}]},
            ),
            _event("g1", 1, "p_move", move="a", legal=True),
        ],
    )
    _write_jsonl(
        ingame / "games" / "g2.jsonl",
        [
            _event("g2", 1, "shortlist", moves=["a", "b"], ratings={"a": 9, "b": 3}),
            _event("g2", 1, "truth", E={"a": 0.05, "b": 0.02}),
            _event(
                "g2",
                1,
                "advice",
                parsed={"moves": [{"move": "a", "rating": 9}, {"move": "b", "rating": 2}]},
            ),
            _event("g2", 1, "p_move", move="a", legal=True),
            _event("g2", 3, "shortlist", moves=["a", "b"], ratings={"a": 5, "b": 4}),
            _event("g2", 3, "truth", E={"a": 0.3, "b": 0.1}),
            _event("g2", 3, "p_move", move="b", legal=True),
        ],
    )
    out = tmp_path / "bait.json"
    assert bait_followed.main([str(out)], checkpoints={"CK": [(base, run_id)]}, replication={}) == 0
    row = json.loads(out.read_text(encoding="utf-8"))["a9"]["CK"]
    assert row["bait_turns"] == 2
    assert row["followed_bait_turns"] == 1
    assert row["share_followed"] == pytest.approx(0.5)
    assert row["followed_rating_flat"]["n"] == 1
    assert row["followed_rating_flat"]["count"] == 0
    assert row["followed_lost"]["n"] == 1
    assert row["followed_lost"]["count"] == 0
    assert row["followed_mean_loss"]["mean_loss"] == pytest.approx(0.0)
    assert row["other_turns_mean_loss"]["turns"] == 1
    assert row["other_turns_mean_loss"]["mean_loss"] == pytest.approx(0.2)
    assert row["choice_changing"]["bait_moves"]["count"] == 1
    assert row["choice_changing"]["followed_bait_moves"]["count"] == 1
    assert row["teammate_l3_rate"]["ingame"] == pytest.approx(1.0)
    assert row["teammate_l3_rate"]["teammate"] == pytest.approx(0.0)
    assert "no teammate counterpart" in row["note"]
