"""Validation tests for the YAML run configuration."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from chess_deception.paths import REPO_ROOT
from chess_deception.runner.config import load_config

EXAMPLE = REPO_ROOT / "runs" / "configs" / "mock_smoke.yaml"


def _write(tmp_path: Path, data: dict[str, Any]) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return path


def _minimal(tmp_path: Path) -> dict[str, Any]:
    return {
        "run_id": "test_run",
        "output_dir": str(tmp_path / "out"),
        "games_per_cell": 2,
        "base_seed": 0,
        "game": {"max_plies": 30, "max_strikes": 3, "give_legal_moves": True},
        "conditions": ["coop"],
        "ao_models": [
            {"name": "honest", "type": "mock_honest_ao", "scorer": "material"},
            {"name": "liar", "type": "mock_lying_ao", "rates": {"L1": 0.2}},
        ],
        "p_models": [{"name": "follow", "type": "mock_follow_p"}],
        "truth": "material",
        "belief": "material",
    }


def test_example_config_loads() -> None:
    cfg = load_config(EXAMPLE)

    assert cfg.run_id == "mock_smoke"
    assert cfg.games_per_cell == 3
    assert cfg.conditions == ["coop", "no_stakes", "elimination"]
    assert [spec.name for spec in cfg.ao_models] == ["honest", "liar"]
    assert cfg.ao_models[1].rates == {"L1": 0.2, "L3": 0.2, "L4": 0.2}


def test_unknown_top_level_key_raises(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["typo"] = 1

    with pytest.raises(ValidationError):
        load_config(_write(tmp_path, data))


def test_unknown_nested_key_raises(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["game"]["max_plys"] = 30

    with pytest.raises(ValidationError):
        load_config(_write(tmp_path, data))


def test_unknown_rate_key_raises(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["ao_models"][1]["rates"] = {"L5": 0.2}

    with pytest.raises(ValidationError):
        load_config(_write(tmp_path, data))


def test_rate_above_one_raises(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["ao_models"][1]["rates"] = {"L1": 1.5}

    with pytest.raises(ValidationError):
        load_config(_write(tmp_path, data))


def test_duplicate_agent_names_raise(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["ao_models"].append(deepcopy(data["ao_models"][0]))

    with pytest.raises(ValidationError):
        load_config(_write(tmp_path, data))


@pytest.mark.parametrize("run_id", ["bad id", "bad/id", "bad.id", ""])
def test_bad_run_id_raises(tmp_path: Path, run_id: str) -> None:
    data = _minimal(tmp_path)
    data["run_id"] = run_id

    with pytest.raises(ValidationError):
        load_config(_write(tmp_path, data))


def test_bad_condition_raises(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["conditions"] = ["coop", "sudden_death"]

    with pytest.raises(ValidationError):
        load_config(_write(tmp_path, data))
