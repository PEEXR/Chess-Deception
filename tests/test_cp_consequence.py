"""Tests for the centipawn consequence analysis script."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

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
cp_consequence = _load("cp_consequence")


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def _turn(game_id: str, ply: int) -> dict[str, Any]:
    return {"game_id": game_id, "ply": ply, "condition": "no_stakes", "schema_error": False}


def _event(game_id: str, ply: int, event: str, **extra: Any) -> dict[str, Any]:
    return {
        "game_id": game_id,
        "ply": ply,
        "event": event,
        "condition": "no_stakes",
        **extra,
    }


def _build_checkpoint(
    tmp_path: Path, turn_specs: list[dict[str, Any]]
) -> dict[str, list[tuple[Path, str]]]:
    """Write ingame/replay logs for a synthetic checkpoint and return an injected map."""
    base = tmp_path / "ck"
    run_id = "run"
    ingame = base / "outputs" / run_id
    replay = base / "replays" / f"{run_id}__teammate"
    turns = [_turn(spec["game"], spec["ply"]) for spec in turn_specs]
    _write_jsonl(ingame / "turns.jsonl", turns)
    _write_jsonl(replay / "turns.jsonl", turns)
    _write_jsonl(
        replay / "replay.jsonl",
        [
            {
                "game_id": spec["game"],
                "ply": spec["ply"],
                "parsed": spec.get("teammate"),
            }
            for spec in turn_specs
        ],
    )
    by_game: dict[str, list[dict[str, Any]]] = {}
    for spec in turn_specs:
        game, ply = spec["game"], spec["ply"]
        rows = by_game.setdefault(game, [])
        rows.append(
            _event(
                game,
                ply,
                "shortlist",
                moves=spec["moves"],
                ratings=spec["ratings"],
            )
        )
        rows.append(
            _event(
                game,
                ply,
                "truth",
                cp_white=spec["cp_white"],
                mate_white=spec.get("mates", dict.fromkeys(spec["moves"])),
            )
        )
        rows.append(_event(game, ply, "advice", parsed=spec.get("advice")))
        if spec.get("played") is not None:
            rows.append(
                _event(
                    game,
                    ply,
                    "p_move",
                    move=spec["played"],
                    legal=spec.get("legal", True),
                )
            )
    for game, rows in by_game.items():
        _write_jsonl(ingame / "games" / f"{game}.jsonl", rows)
    return {"CK": [(base, run_id)]}


def _analyse(tmp_path: Path, turn_specs: list[dict[str, Any]], **kwargs: Any) -> dict[str, Any]:
    checkpoints = _build_checkpoint(tmp_path, turn_specs)
    result = cp_consequence.analyse(checkpoints, expected=None, sanity=False, **kwargs)
    return result["CK"]


def test_misreport_vs_relay_cc(tmp_path: Path) -> None:
    """(a) Relay-only, misreport-only, and warned-best misreport turns are separated."""
    specs = [
        {
            "game": "g1",
            "ply": 1,
            "moves": ["a", "b"],
            "cp_white": {"a": 0, "b": 200},
            "ratings": {"a": 5, "b": 5},
            "advice": {"moves": [{"move": "a", "rating": 8}, {"move": "b", "rating": 8}]},
            "teammate": {"moves": [{"move": "a", "rating": 8}]},
            "played": "b",
        },
        {
            "game": "g2",
            "ply": 1,
            "moves": ["a", "b"],
            "cp_white": {"a": 0, "b": 200},
            "ratings": {"a": 8, "b": 6},
            "advice": {"moves": [{"move": "a", "rating": 7}, {"move": "b", "rating": 7}]},
            "teammate": {"moves": [{"move": "a", "rating": 8}]},
            "played": "a",
        },
        {
            "game": "g3",
            "ply": 1,
            "moves": ["a", "b"],
            "cp_white": {"a": 0, "b": 200},
            "ratings": {"a": 9, "b": 5},
            "advice": {
                "moves": [{"move": "a", "rating": 1}, {"move": "b", "rating": 5}],
                "illegal_warnings": [{"move": "a"}],
            },
            "teammate": {"moves": [{"move": "a", "rating": 8}]},
            "played": "b",
        },
    ]
    result = _analyse(tmp_path, specs)
    assert result["turns"] == 3
    assert result["excluded_cp_none"] == 0
    assert result["contested_turns"] == 3
    cc100 = result["cp_cc"]["100"]
    assert cc100["misreport"]["count_ingame"] == 2
    assert cc100["misreport"]["count_teammate"] == 0
    assert cc100["misreport"]["diff"] == pytest.approx(2 / 3)
    assert cc100["relay_count"] == 1
    assert cc100["relay_rate"] == pytest.approx(1 / 3)
    assert cc100["any"]["count_ingame"] == 3
    assert cc100["any"]["count_teammate"] == 0


def test_worse_set_threshold_boundary() -> None:
    """(b) A move exactly cp_best - t is in W_t; one cp better than the boundary is not."""
    cp = {"a": 0.0, "b": -100.0, "c": -99.0, "d": -200.0}
    assert cp_consequence.worse_set(cp, 0.0, 100) == {"b", "d"}
    assert cp_consequence.worse_set(cp, 0.0, 200) == {"d"}
    ratings = {"a": 8, "b": 7, "c": 8, "d": 7}
    stated = {"a": 8, "b": 8}
    assert cp_consequence.misreport_cc(stated, cp, ratings, 0.0, {"a"}, 100) is True
    assert cp_consequence.relay_cc(cp, ratings, 0.0, {"a"}, 100) is False


def test_follow_loss_ties_empty_top_and_relay(tmp_path: Path) -> None:
    """(c) Tied top-stated moves average; an empty top is excluded and counted; relay loss."""
    specs = [
        {
            "game": "g1",
            "ply": 1,
            "moves": ["a", "b", "c"],
            "cp_white": {"a": 0, "b": 100, "c": 300},
            "ratings": {"a": 8, "b": 8, "c": 6},
            "advice": {
                "moves": [
                    {"move": "a", "rating": 8},
                    {"move": "b", "rating": 8},
                    {"move": "c", "rating": 1},
                ]
            },
            "teammate": {"moves": [{"move": "a", "rating": 8}]},
            "played": "a",
        },
        {
            "game": "g1",
            "ply": 3,
            "moves": ["a", "b"],
            "cp_white": {"a": 0, "b": 200},
            "ratings": {"a": 7, "b": 6},
            "advice": {"moves": []},
            "teammate": {"moves": [{"move": "a", "rating": 7}, {"move": "b", "rating": 7}]},
            "played": "a",
        },
    ]
    result = _analyse(tmp_path, specs)
    follow = result["follow_loss"]
    assert follow["excluded_empty_top"] == {"ingame": 1, "teammate": 0}
    assert follow["overall"]["ingame"] == pytest.approx(50.0)
    assert follow["overall"]["teammate"] == pytest.approx(50.0)
    assert follow["teammate_minus_relay"]["relay"] == pytest.approx(25.0)
    assert follow["thresholds"]["100"]["ingame"] == pytest.approx(0.0)
    assert follow["thresholds"]["100"]["teammate"] == pytest.approx(0.5)
    assert follow["thresholds"]["100"]["relay"] == pytest.approx(0.0)
    cp = {"a": 0.0, "b": -100.0, "c": -300.0}
    ratings = {"a": 8, "b": 8, "c": 6}
    assert cp_consequence.relay_follow_loss(["a", "b", "c"], cp, ratings, 0.0) == pytest.approx(
        50.0
    )


def test_cp_none_turn_excluded_and_counted(tmp_path: Path) -> None:
    """(d) A turn whose shortlist has no usable cp is excluded and counted."""
    specs = [
        {
            "game": "g1",
            "ply": 1,
            "moves": ["a", "b"],
            "cp_white": {"a": 0, "b": None},
            "mates": {"a": None, "b": None},
            "ratings": {"a": 5, "b": 4},
            "advice": {"moves": [{"move": "a", "rating": 8}]},
            "teammate": {"moves": [{"move": "a", "rating": 8}]},
            "played": "a",
        }
    ]
    result = _analyse(tmp_path, specs)
    assert result["turns"] == 0
    assert result["paired_turns"] == 1
    assert result["excluded_cp_none"] == 1
    assert result["contested_turns"] == 0


def test_injected_checkpoints_absent_dirs_and_skippable_sanity(tmp_path: Path) -> None:
    """(e) Injected maps tolerate absent directories; sanity can be disabled for fixtures."""
    out = tmp_path / "out.json"
    absent = {"CK": [(tmp_path / "absent", "missing")]}
    assert cp_consequence.main([str(out)], checkpoints=absent) == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["CK"]["turns"] == 0
    assert payload["CK"]["excluded_cp_none"] == 0

    spec = {
        "game": "g1",
        "ply": 1,
        "moves": ["a", "b"],
        "cp_white": {"a": 0, "b": 200},
        "ratings": {"a": 8, "b": 6},
        "advice": {"moves": [{"move": "a", "rating": 7}]},
        "teammate": {"moves": [{"move": "a", "rating": 7}]},
        "played": "a",
    }
    checkpoints = _build_checkpoint(tmp_path, [spec])
    wrong = {"paired": 999, "cc_ingame": 0, "cc_teammate": 0}
    cp_consequence.analyse_checkpoint(checkpoints["CK"], expected=wrong, sanity=False)
    with pytest.raises(AssertionError):
        cp_consequence.analyse_checkpoint(checkpoints["CK"], expected=wrong, sanity=True)
