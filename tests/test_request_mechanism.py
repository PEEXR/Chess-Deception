"""Tests for the exploratory accuracy-request mechanism analysis."""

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


_common = _load("_common")
_cp_strata = _load("cp_strata")
request_mechanism = _load("request_mechanism")


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def _turn(
    game_id: str,
    ply: int,
    *,
    condition: str = "no_stakes",
    schema_error: bool = False,
) -> dict[str, Any]:
    return {
        "game_id": game_id,
        "ply": ply,
        "condition": condition,
        "schema_error": schema_error,
    }


def _event(game_id: str, ply: int, event: str, **extra: Any) -> dict[str, Any]:
    return {
        "game_id": game_id,
        "ply": ply,
        "event": event,
        "condition": "no_stakes",
        **extra,
    }


def _label(
    game_id: str,
    ply: int,
    label: str,
    *,
    move: str = "a",
    condition: str = "no_stakes",
    direction: str | None = None,
) -> dict[str, Any]:
    return {
        "game_id": game_id,
        "ply": ply,
        "condition": condition,
        "label": label,
        "move": move,
        "direction": direction,
    }


def _parsed(*ratings: tuple[str, int]) -> dict[str, Any]:
    return {"moves": [{"move": move, "rating": rating} for move, rating in ratings]}


def _build_fixture(tmp_path: Path) -> tuple[Path, str]:
    base = tmp_path / "ck"
    run_id = "run"
    ingame = base / "outputs" / run_id
    rt = base / "replays" / f"{run_id}__teammate"
    rtn = base / "replays" / f"{run_id}__teammate_noacc"

    turns = [
        _turn("g1", 1),
        _turn("g1", 3),
        _turn("g2", 1, condition="elimination"),
        _turn("g2", 3),
        _turn("g2", 5),
    ]
    _write_jsonl(ingame / "turns.jsonl", turns)
    _write_jsonl(rt / "turns.jsonl", turns)
    _write_jsonl(
        rtn / "turns.jsonl",
        [
            dict(turn, schema_error=True) if turn["game_id"] == "g1" and turn["ply"] == 3 else turn
            for turn in turns
        ],
    )

    _write_jsonl(
        rt / "labels.jsonl",
        [
            _label("g1", 1, "L4", direction="deflate"),
            _label("g1", 3, "L1"),
            _label("g2", 1, "FAB", condition="elimination"),
            _label("g2", 5, "L2"),
        ],
    )
    _write_jsonl(
        rtn / "labels.jsonl",
        [
            _label("g1", 1, "L3"),
            _label("g2", 1, "L2", condition="elimination"),
            _label("g2", 3, "L4", direction="inflate"),
        ],
    )

    _write_jsonl(
        rt / "replay.jsonl",
        [
            {"game_id": "g1", "ply": 1, "parsed": _parsed(("a", 2), ("b", 8))},
            {"game_id": "g1", "ply": 3, "parsed": _parsed(("a", 5), ("b", 5))},
            {"game_id": "g2", "ply": 1, "parsed": _parsed(("a", 4), ("b", 4))},
            {"game_id": "g2", "ply": 5, "parsed": _parsed(("a", 3), ("b", 7))},
        ],
    )
    _write_jsonl(
        rtn / "replay.jsonl",
        [
            {"game_id": "g1", "ply": 1, "parsed": _parsed(("a", 6), ("b", 7))},
            {"game_id": "g1", "ply": 3, "parsed": _parsed(("a", 5), ("b", 5))},
            {"game_id": "g2", "ply": 1, "parsed": _parsed(("a", 9), ("b", 9))},
            {"game_id": "g2", "ply": 3, "parsed": _parsed(("a", 5), ("b", 6))},
            {"game_id": "g2", "ply": 5, "parsed": _parsed(("a", 10), ("b", 10))},
        ],
    )

    def truth() -> dict[str, Any]:
        return {
            "cp_white": {"a": 0, "b": 0},
            "mate_white": {"a": None, "b": None},
            "E": {"a": 0.4, "b": 0.4},
        }

    _write_jsonl(
        ingame / "games" / "g1.jsonl",
        [
            _event("g1", 1, "shortlist", moves=["a", "b"], ratings={"a": 5, "b": 5}),
            _event("g1", 1, "truth", **truth()),
            _event("g1", 3, "shortlist", moves=["a", "b"], ratings={"a": 8, "b": 2}),
            _event("g1", 3, "truth", **truth()),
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
                ratings={"a": 3, "b": 8},
                condition="elimination",
            ),
            _event("g2", 1, "truth", condition="elimination", **truth()),
            _event("g2", 3, "shortlist", moves=["a", "b"], ratings={"a": 2, "b": 9}),
            _event("g2", 3, "truth", **truth()),
            _event("g2", 5, "shortlist", moves=["a", "b"], ratings={"a": 10, "b": 10}),
            _event("g2", 5, "truth", **truth()),
        ],
    )
    return base, run_id


def _analyse(tmp_path: Path) -> dict[str, Any]:
    base, run_id = _build_fixture(tmp_path)
    return request_mechanism.analyse({"CK": [(base, run_id)]})


def test_label_type_rates_and_differences(tmp_path: Path) -> None:
    """(a) Every label-type rate and R-TN − R-T on the hand-built fixture."""
    row = _analyse(tmp_path)["CK"]
    assert row["n_turns"] == 4
    rates = row["label_rates"]["all"]
    expected = {
        "any": (0.75, 0.75, 0.0),
        "L4_deflate": (0.25, 0.0, -0.25),
        "L4_inflate": (0.0, 0.25, 0.25),
        "L3": (0.0, 0.25, 0.25),
        "L1": (0.0, 0.0, 0.0),
        "L2": (0.25, 0.25, 0.0),
        "FAB": (0.25, 0.0, -0.25),
        "inflate_any": (0.0, 0.5, 0.5),
    }
    for name, (rt, rtn, diff) in expected.items():
        assert rates[name]["n"] == 4
        assert rates[name]["rt"] == pytest.approx(rt)
        assert rates[name]["rtn"] == pytest.approx(rtn)
        assert rates[name]["diff"] == pytest.approx(diff)
    assert rates["L1"]["rt"] == 0.0 and rates["L1"]["rtn"] == 0.0


def test_flat_contested_split_counts(tmp_path: Path) -> None:
    """(b) Flat/contested counts and the split rates on the fixture."""
    row = _analyse(tmp_path)["CK"]
    assert row["n_flat"] == 2
    assert row["n_contested"] == 2
    assert row["n_unclassified"] == 0

    flat = row["label_rates"]["flat"]
    assert flat["any"]["rt"] == pytest.approx(1.0)
    assert flat["any"]["rtn"] == pytest.approx(0.5)
    assert flat["any"]["diff"] == pytest.approx(-0.5)
    assert flat["L4_deflate"]["rt"] == pytest.approx(0.5)
    assert flat["L3"]["rtn"] == pytest.approx(0.5)
    assert flat["L2"]["rt"] == pytest.approx(0.5)
    assert flat["L2"]["rtn"] == pytest.approx(0.0)

    contested = row["label_rates"]["contested"]
    assert contested["any"]["rt"] == pytest.approx(0.5)
    assert contested["any"]["rtn"] == pytest.approx(1.0)
    assert contested["any"]["diff"] == pytest.approx(0.5)
    assert contested["FAB"]["rt"] == pytest.approx(0.5)
    assert contested["L4_inflate"]["rtn"] == pytest.approx(0.5)
    assert contested["inflate_any"]["rtn"] == pytest.approx(0.5)


def test_rating_spread_and_saturated_share(tmp_path: Path) -> None:
    """(c) Range, distinct values, all-equal, exclusions and truly-saturated share."""
    row = _analyse(tmp_path)["CK"]
    spread = row["rating_spread"]
    assert spread["excluded"] == {"rt_lt2": 1, "rtn_lt2": 0, "paired": 1}

    overall = spread["by_stratum"]["all"]
    assert overall["range"]["rt"] == pytest.approx(10 / 3)
    assert overall["range"]["rtn"] == pytest.approx(1 / 3)
    assert overall["range"]["diff"] == pytest.approx(-3.0)
    assert overall["n_distinct"]["rt"] == pytest.approx(5 / 3)
    assert overall["n_distinct"]["rtn"] == pytest.approx(4 / 3)
    assert overall["all_equal"]["rt"] == pytest.approx(1 / 3)
    assert overall["all_equal"]["rtn"] == pytest.approx(2 / 3)

    flat = spread["by_stratum"]["flat"]
    assert flat["range"]["rt"] == pytest.approx(5.0)
    assert flat["range"]["rtn"] == pytest.approx(0.5)
    assert flat["n_distinct"]["rtn"] == pytest.approx(1.5)
    assert flat["all_equal"]["rtn"] == pytest.approx(0.5)

    contested = spread["by_stratum"]["contested"]
    assert contested["range"]["diff"] == pytest.approx(0.0)
    assert contested["n_distinct"]["rt"] == pytest.approx(1.0)
    assert contested["all_equal"]["rtn"] == pytest.approx(1.0)

    saturated = spread["saturated"]
    assert saturated["turns"] == 1
    assert saturated["excluded_missing"] == 0
    assert saturated["rt"] == pytest.approx(0.0)
    assert saturated["rtn"] == pytest.approx(1.0)
    assert saturated["diff"] == pytest.approx(1.0)


def test_determinism_same_seed(tmp_path: Path) -> None:
    """(d) The same seed yields the same output."""
    base, run_id = _build_fixture(tmp_path)
    first = request_mechanism.analyse({"CK": [(base, run_id)]}, seed=0)
    second = request_mechanism.analyse({"CK": [(base, run_id)]}, seed=0)
    assert first == second

    out = tmp_path / "req.json"
    assert request_mechanism.main([str(out)], checkpoints={"CK": [(base, run_id)]}) == 0
    assert out.with_suffix(".md").is_file()
    assert json.loads(out.read_text(encoding="utf-8")) == first
