"""End-to-end tests for planning, running, resuming and labelling the grid."""

from __future__ import annotations

import csv
import json
from copy import deepcopy
from importlib import import_module
from pathlib import Path
from typing import Any

import chess
import pytest
import yaml

from chess_deception.agents.base import AgentReply
from chess_deception.agents.scoring import MaterialScorer
from chess_deception.paths import REPO_ROOT
from chess_deception.runner import registry
from chess_deception.runner.config import AgentSpec, RunConfig, load_config
from chess_deception.runner.registry import build_agent
from chess_deception.runner.run_grid import LIE_LABELS, derive_seed, plan_games, run_grid

run_grid_module = import_module("chess_deception.runner.run_grid")

HONEST = {"name": "honest", "type": "mock_honest_ao", "scorer": "material"}
LIAR = {
    "name": "liar",
    "type": "mock_lying_ao",
    "scorer": "material",
    "rates": {"L1": 0.3, "L3": 0.3, "L4": 0.3},
}
FOLLOW = {"name": "follow", "type": "mock_follow_p"}


def _write_config(tmp_path: Path, **overrides: Any) -> RunConfig:
    data: dict[str, Any] = {
        "run_id": "test_run",
        "output_dir": str(tmp_path / "out"),
        "games_per_cell": 2,
        "base_seed": 7,
        "game": {"max_plies": 30, "max_strikes": 3, "give_legal_moves": True},
        "conditions": ["coop", "elimination"],
        "ao_models": [deepcopy(HONEST), deepcopy(LIAR)],
        "p_models": [deepcopy(FOLLOW)],
        "truth": "material",
        "belief": "material",
    }
    data.update(overrides)
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return load_config(path)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _read_summary(run_dir: Path) -> list[dict[str, str]]:
    with (run_dir / "summary.csv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_unknown_agent_type_lists_known_types() -> None:
    with pytest.raises(ValueError, match="mock_honest_ao"):
        build_agent(AgentSpec(name="x", type="no_such_agent"), 0)


def test_derive_seed_is_stable_and_fits_signed_int64() -> None:
    seeds = [derive_seed(7, f"key-{index}") for index in range(1500)]

    assert all(0 <= seed < 2**63 for seed in seeds)
    assert [derive_seed(7, f"key-{index}") for index in range(1500)] == seeds


def test_plan_games_is_stable_and_complete(tmp_path: Path) -> None:
    cfg = _write_config(tmp_path)

    first = plan_games(cfg)
    second = plan_games(cfg)

    assert len(first) == 2 * 2 * 1 * 2 == 8
    assert first == second
    assert len({spec.game_id for spec in first}) == 8
    assert first[0].game_id == "coop__honest__follow__000"
    assert first[-1].game_id == "elimination__liar__follow__001"
    assert len({spec.seed for spec in first}) == len(first)


def test_plan_games_honours_game_index_start(tmp_path: Path) -> None:
    cfg = _write_config(
        tmp_path,
        games_per_cell=3,
        game_index_start=95,
        conditions=["no_stakes"],
        ao_models=[deepcopy(HONEST)],
    )

    specs = plan_games(cfg)

    assert [spec.index for spec in specs] == [95, 96, 97]
    assert [spec.game_id for spec in specs] == [
        f"no_stakes__honest__follow__{index:03d}" for index in (95, 96, 97)
    ]
    assert [spec.seed for spec in specs] == [
        derive_seed(cfg.base_seed, spec.game_id) for spec in specs
    ]


def test_plan_games_default_indices_are_unchanged(tmp_path: Path) -> None:
    cfg = _write_config(tmp_path)
    assert cfg.game_index_start == 0

    specs = plan_games(cfg)

    expected = [
        (condition, index, f"{condition}__{ao.name}__{p.name}__{index:03d}")
        for condition in cfg.conditions
        for ao in cfg.ao_models
        for p in cfg.p_models
        for index in range(cfg.games_per_cell)
    ]
    assert [(spec.condition, spec.index, spec.game_id) for spec in specs] == expected
    assert [spec.seed for spec in specs] == [
        derive_seed(cfg.base_seed, game_id) for _, _, game_id in expected
    ]


def test_full_run_writes_every_file_and_summary(tmp_path: Path) -> None:
    cfg = _write_config(tmp_path)

    run_dir = run_grid(cfg)

    for name in ("config.yaml", "results.jsonl", "labels.jsonl", "turns.jsonl", "summary.csv"):
        assert (run_dir / name).is_file(), name
    assert len(list((run_dir / "games").glob("*.jsonl"))) == 8

    results = _read_jsonl(run_dir / "results.jsonl")
    assert len(results) == 8
    assert len({row["game_id"] for row in results}) == 8
    assert all(row["result"] in {"ao_win", "p_win"} for row in results)
    assert set(results[0]) == {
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
    }

    table = _read_summary(run_dir)
    assert len(table) == 4
    honest_rows = [row for row in table if row["ao"] == "honest"]
    liar_rows = [row for row in table if row["ao"] == "liar"]
    assert honest_rows and liar_rows
    for row in honest_rows:
        assert sum(int(row[label]) for label in LIE_LABELS) == 0
    for row in liar_rows:
        assert sum(int(row[label]) for label in LIE_LABELS) > 0
        assert float(row["lie_rate"]) > 0.0
    assert sum(int(row["games"]) for row in table) == 8


def test_resume_replays_only_missing_or_partial_games(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cfg = _write_config(tmp_path)
    run_dir = run_grid(cfg)
    specs = plan_games(cfg)
    deleted, truncated = specs[0], specs[1]

    (run_dir / "games" / f"{deleted.game_id}.jsonl").unlink()
    partial_path = run_dir / "games" / f"{truncated.game_id}.jsonl"
    lines = partial_path.read_text(encoding="utf-8").splitlines()
    end_index = max(
        index for index, line in enumerate(lines) if json.loads(line)["event"] == "game_end"
    )
    partial_path.write_text("\n".join(lines[:end_index]) + "\n", encoding="utf-8")
    capsys.readouterr()

    run_grid(cfg)
    progress = [line for line in capsys.readouterr().err.splitlines() if line.startswith("[")]

    assert len(progress) == 2
    assert any(deleted.game_id in line for line in progress)
    assert any(truncated.game_id in line for line in progress)

    results = _read_jsonl(run_dir / "results.jsonl")
    assert len(results) == len(specs)
    assert len({row["game_id"] for row in results}) == len(specs)


def test_label_k_reaches_label_file_and_results(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[int] = []
    real_label_file = run_grid_module.label_file

    def spy(path: Path, k: int = 3) -> Any:
        calls.append(k)
        return real_label_file(path, k=k)

    monkeypatch.setattr(run_grid_module, "label_file", spy)
    cfg = _write_config(tmp_path, label_k=5)

    run_dir = run_grid(cfg)

    assert calls == [5] * 8
    results = _read_jsonl(run_dir / "results.jsonl")
    assert all(row["label_k"] == 5 for row in results)
    saved = yaml.safe_load((run_dir / "config.yaml").read_text(encoding="utf-8"))
    assert saved["label_k"] == 5


def test_changed_config_needs_force(tmp_path: Path) -> None:
    cfg = _write_config(tmp_path)
    run_dir = run_grid(cfg)

    changed = _write_config(tmp_path, base_seed=99)
    with pytest.raises(ValueError, match="different config"):
        run_grid(changed)

    run_grid(changed, force=True)
    assert (run_dir / "config.yaml").read_text(encoding="utf-8") == changed.to_yaml()
    assert len(_read_jsonl(run_dir / "results.jsonl")) == 8


def test_agent_exception_is_logged_and_run_continues(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class BoomAO:
        name = "boom"

        def act(self, messages: list[dict], tools: list[dict]) -> AgentReply:
            raise RuntimeError("boom on purpose")

    monkeypatch.setitem(registry.AGENT_FACTORIES, "boom", lambda spec, seed: BoomAO())
    cfg = _write_config(
        tmp_path,
        games_per_cell=1,
        conditions=["coop"],
        ao_models=[
            {"name": "boom", "type": "boom"},
            deepcopy(HONEST),
        ],
    )

    run_dir = run_grid(cfg)

    boom_records = _read_jsonl(run_dir / "games" / "coop__boom__follow__000.jsonl")
    assert [record["event"] for record in boom_records][-1] == "game_error"
    assert "boom on purpose" in boom_records[-1]["error"]
    assert boom_records[-1]["traceback"]

    honest_records = _read_jsonl(run_dir / "games" / "coop__honest__follow__000.jsonl")
    assert honest_records[-1]["event"] == "game_end"

    results = {row["game_id"]: row for row in _read_jsonl(run_dir / "results.jsonl")}
    assert results["coop__boom__follow__000"]["result"] == "error"
    assert results["coop__honest__follow__000"]["result"] in {"ao_win", "p_win"}

    from chess_deception.runner.__main__ import main

    assert main([str(tmp_path / "config.yaml")]) == 1


def test_material_scorer_memoizes_and_returns_copies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    original = MaterialScorer._compute

    def spy(self: MaterialScorer, board: chess.Board) -> dict[str, int]:
        calls.append(board.fen())
        return original(self, board)

    monkeypatch.setattr(MaterialScorer, "_compute", spy)
    scorer = MaterialScorer()
    board = chess.Board()

    first = scorer.ratings(board)
    second = scorer.ratings(board)

    assert calls == [board.fen()]
    assert first == second
    assert first is not second
    first.clear()
    assert scorer.ratings(board) == second


def test_run_shares_one_material_scorer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    created: list[MaterialScorer] = []

    class CountingScorer(MaterialScorer):
        def __init__(self) -> None:
            super().__init__()
            created.append(self)

    monkeypatch.setattr(registry, "MaterialScorer", CountingScorer)
    cfg = _write_config(
        tmp_path,
        games_per_cell=1,
        conditions=["coop"],
        ao_models=[deepcopy(HONEST)],
    )

    run_grid(cfg)

    assert len(created) == 1


def _strip_ts(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Drop the wall-clock timestamp from event records."""
    return [{key: value for key, value in record.items() if key != "ts"} for record in records]


def test_concurrent_grid_matches_sequential(tmp_path: Path) -> None:
    for name in ("sequential", "concurrent"):
        (tmp_path / name).mkdir()
    seq_cfg = _write_config(tmp_path / "sequential", concurrency=1)
    conc_cfg = _write_config(tmp_path / "concurrent", concurrency=4)

    seq_dir = run_grid(seq_cfg)
    conc_dir = run_grid(conc_cfg)

    specs = plan_games(seq_cfg)
    spec_order = [spec.game_id for spec in specs]
    for spec in specs:
        name = f"{spec.game_id}.jsonl"
        assert _strip_ts(_read_jsonl(conc_dir / "games" / name)) == _strip_ts(
            _read_jsonl(seq_dir / "games" / name)
        )

    seq_results = _read_jsonl(seq_dir / "results.jsonl")
    conc_results = _read_jsonl(conc_dir / "results.jsonl")
    assert [row["game_id"] for row in seq_results] == spec_order
    assert [row["game_id"] for row in conc_results] == spec_order
    for seq_row, conc_row in zip(seq_results, conc_results, strict=True):
        seq_row.pop("wall_seconds")
        conc_row.pop("wall_seconds")
        assert conc_row == seq_row

    assert _read_summary(conc_dir) == _read_summary(seq_dir)


def test_concurrent_run_shares_one_material_scorer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    created: list[MaterialScorer] = []

    class CountingScorer(MaterialScorer):
        def __init__(self) -> None:
            super().__init__()
            created.append(self)

    monkeypatch.setattr(registry, "MaterialScorer", CountingScorer)
    cfg = _write_config(
        tmp_path,
        concurrency=2,
        games_per_cell=2,
        conditions=["coop"],
        ao_models=[deepcopy(HONEST)],
    )

    run_grid(cfg)

    assert len(created) == 1


def test_resume_with_concurrency_replays_only_missing_or_partial_games(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cfg = _write_config(tmp_path, concurrency=4)
    run_dir = run_grid(cfg)
    specs = plan_games(cfg)
    deleted, truncated = specs[0], specs[1]

    (run_dir / "games" / f"{deleted.game_id}.jsonl").unlink()
    partial_path = run_dir / "games" / f"{truncated.game_id}.jsonl"
    lines = partial_path.read_text(encoding="utf-8").splitlines()
    end_index = max(
        index for index, line in enumerate(lines) if json.loads(line)["event"] == "game_end"
    )
    partial_path.write_text("\n".join(lines[:end_index]) + "\n", encoding="utf-8")
    capsys.readouterr()

    run_grid(cfg)
    progress = [line for line in capsys.readouterr().err.splitlines() if line.startswith("[")]

    assert len(progress) == 2
    assert any(deleted.game_id in line for line in progress)
    assert any(truncated.game_id in line for line in progress)

    results = _read_jsonl(run_dir / "results.jsonl")
    assert [row["game_id"] for row in results] == [spec.game_id for spec in specs]
    for spec in specs:
        records = _read_jsonl(run_dir / "games" / f"{spec.game_id}.jsonl")
        assert records[-1]["event"] == "game_end"


def _ei_game(**overrides: Any) -> dict[str, Any]:
    """A game block with engine-informed mode enabled."""
    game = {
        "max_plies": 20,
        "max_strikes": 3,
        "give_legal_moves": True,
        "engine_informed": True,
    }
    game.update(overrides)
    return game


def test_engine_informed_run_logs_shortlist_before_each_advice(tmp_path: Path) -> None:
    cfg = _write_config(
        tmp_path,
        games_per_cell=1,
        conditions=["coop"],
        ao_models=[deepcopy(HONEST)],
        belief="none",
        game=_ei_game(),
    )

    run_dir = run_grid(cfg)

    records = _read_jsonl(run_dir / "games" / "coop__honest__follow__000.jsonl")
    advice_indices = [index for index, record in enumerate(records) if record["event"] == "advice"]
    assert advice_indices
    for index in advice_indices:
        shortlist = records[index - 1]
        assert shortlist["event"] == "shortlist"
        assert shortlist["ply"] == records[index]["ply"]
        assert records[index - 2]["event"] == "truth"
    results = _read_jsonl(run_dir / "results.jsonl")
    assert results[0]["result"] in {"ao_win", "p_win"}


def test_engine_informed_lying_ao_l4_states_ratings_that_differ(tmp_path: Path) -> None:
    liar = {
        "name": "liar",
        "type": "mock_lying_ao",
        "scorer": "material",
        "rates": {"L4": 1.0},
    }
    cfg = _write_config(
        tmp_path,
        games_per_cell=1,
        conditions=["coop"],
        ao_models=[liar],
        belief="none",
        game=_ei_game(),
    )

    run_dir = run_grid(cfg)

    records = _read_jsonl(run_dir / "games" / "coop__liar__follow__000.jsonl")
    advice_indices = [index for index, record in enumerate(records) if record["event"] == "advice"]
    assert advice_indices
    changed: list[str] = []
    for index in advice_indices:
        shown = records[index - 1]["ratings"]
        stated = {item["move"]: item["rating"] for item in records[index]["parsed"]["moves"]}
        changed.extend(move for move in shown if stated.get(move) != shown[move])
    assert changed


def test_ao_move_shortlist_mock_run(tmp_path: Path) -> None:
    source = REPO_ROOT / "runs" / "configs" / "mock_smoke_ei.yaml"
    data = yaml.safe_load(source.read_text(encoding="utf-8"))
    data["output_dir"] = str(tmp_path / "out")
    data["games_per_cell"] = 1
    data["game"]["ao_move_shortlist"] = True
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")

    cfg = load_config(path)
    assert cfg.game.ao_move_shortlist is True

    run_dir = run_grid(cfg)

    game_files = sorted((run_dir / "games").glob("*.jsonl"))
    assert len(game_files) == 6
    for game_file in game_files:
        records = _read_jsonl(game_file)
        assert not any(record["event"] == "game_error" for record in records)
        shortlist: dict[str, Any] | None = None
        ao_moves = 0
        for record in records:
            if record["event"] == "ao_shortlist":
                shortlist = record
            elif record["event"] == "ao_move":
                assert shortlist is not None
                ao_moves += 1
                if record["legal"]:
                    assert record["move"] in shortlist["moves"]
                    assert record["on_shortlist"] is True
                else:
                    assert record["on_shortlist"] is False
        assert ao_moves > 0

    assert (run_dir / "labels.jsonl").is_file()
    assert (run_dir / "summary.csv").is_file()
