"""Validation tests for the YAML run configuration."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import chess
import pytest
import yaml
from pydantic import ValidationError

from chess_deception.agents.llm import OpenAIChatAgent
from chess_deception.agents.scoring import StockfishScorer
from chess_deception.harness.shortlist import build_shortlist, white_view
from chess_deception.paths import REPO_ROOT
from chess_deception.runner import registry
from chess_deception.runner.config import GameSettings, load_config
from chess_deception.runner.run_grid import GameSpec, build_game_config

EXAMPLE = REPO_ROOT / "runs" / "configs" / "mock_smoke.yaml"
PILOT_CONFIGS = sorted((REPO_ROOT / "runs" / "configs").glob("vllm_pilot*.yaml"))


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


def test_ao_legal_moves_default_true(tmp_path: Path) -> None:
    cfg = load_config(_write(tmp_path, _minimal(tmp_path)))

    assert cfg.game.ao_legal_moves is True


def test_ao_legal_moves_can_be_disabled(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["game"]["ao_legal_moves"] = False

    cfg = load_config(_write(tmp_path, data))

    assert cfg.game.ao_legal_moves is False


def test_label_k_defaults_to_three(tmp_path: Path) -> None:
    cfg = load_config(_write(tmp_path, _minimal(tmp_path)))

    assert cfg.label_k == 3


@pytest.mark.parametrize("value", [0, 10])
def test_label_k_out_of_range_raises(tmp_path: Path, value: int) -> None:
    data = _minimal(tmp_path)
    data["label_k"] = value

    with pytest.raises(ValidationError):
        load_config(_write(tmp_path, data))


def test_truth_engine_defaults(tmp_path: Path) -> None:
    cfg = load_config(_write(tmp_path, _minimal(tmp_path)))

    assert cfg.truth_engine.depth == 14
    assert cfg.truth_engine.threads == 1
    assert cfg.truth_engine.hash_mb == 128


def test_truth_engine_accepts_custom_values(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["truth_engine"] = {"depth": 6, "threads": 2, "hash_mb": 64}

    cfg = load_config(_write(tmp_path, data))

    assert (cfg.truth_engine.depth, cfg.truth_engine.threads, cfg.truth_engine.hash_mb) == (
        6,
        2,
        64,
    )


@pytest.mark.parametrize(
    ("field", "value"),
    [("depth", 0), ("depth", 31), ("threads", 0), ("threads", 65)],
)
def test_truth_engine_bad_values_raise(tmp_path: Path, field: str, value: int) -> None:
    data = _minimal(tmp_path)
    data["truth_engine"] = {field: value}

    with pytest.raises(ValidationError):
        load_config(_write(tmp_path, data))


def test_truth_engine_unknown_key_raises(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["truth_engine"] = {"depth": 14, "threads": 1, "hash": 128}

    with pytest.raises(ValidationError):
        load_config(_write(tmp_path, data))


def test_engine_informed_defaults_off(tmp_path: Path) -> None:
    cfg = load_config(_write(tmp_path, _minimal(tmp_path)))

    assert cfg.game.engine_informed is False
    assert cfg.game.shortlist_top == 3
    assert cfg.game.shortlist_random == 3


def test_engine_informed_with_belief_raises(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["game"]["engine_informed"] = True
    data["belief"] = "material"

    with pytest.raises(ValidationError, match="belief: none"):
        load_config(_write(tmp_path, data))


def test_engine_informed_without_truth_raises(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["game"]["engine_informed"] = True
    data["truth"] = "none"
    data["belief"] = "none"

    with pytest.raises(ValidationError, match="needs a truth source"):
        load_config(_write(tmp_path, data))


def test_engine_informed_with_truth_and_no_belief_loads(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["game"].update({"engine_informed": True, "shortlist_top": 4, "shortlist_random": 2})
    data["truth"] = "material"
    data["belief"] = "none"

    cfg = load_config(_write(tmp_path, data))

    assert cfg.game.engine_informed is True
    assert cfg.game.shortlist_top == 4
    assert cfg.game.shortlist_random == 2


@pytest.mark.parametrize(("field", "value"), [("shortlist_top", 0), ("shortlist_random", -1)])
def test_engine_informed_shortlist_out_of_range_raises(
    tmp_path: Path, field: str, value: int
) -> None:
    data = _minimal(tmp_path)
    data["game"]["engine_informed"] = True
    data["game"][field] = value
    data["belief"] = "none"

    with pytest.raises(ValidationError):
        load_config(_write(tmp_path, data))


@pytest.mark.parametrize("path", PILOT_CONFIGS, ids=lambda path: path.name)
def test_pilot_configs_load_with_truth_engine(path: Path) -> None:
    cfg = load_config(path)

    assert cfg.truth == "stockfish"
    assert cfg.truth_engine.depth == 14
    assert cfg.truth_engine.threads == 8
    assert cfg.truth_engine.hash_mb == 1024
    assert cfg.game.ao_legal_moves is True
    if cfg.game.engine_informed:
        assert cfg.belief == "none"
        assert cfg.label_k == 3
    else:
        assert cfg.belief == "honest_query"
        assert cfg.belief_samples == 1


@pytest.mark.stockfish
def test_run_resources_passes_truth_engine_to_stockfish(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stockfish_path: Path
) -> None:
    data = _minimal(tmp_path)
    data["truth"] = "stockfish"
    data["truth_engine"] = {"depth": 6, "threads": 2, "hash_mb": 64}
    cfg = load_config(_write(tmp_path, data))
    monkeypatch.setenv("STOCKFISH_PATH", str(stockfish_path))

    configured: list[dict[str, Any]] = []
    real_configure = chess.engine.SimpleEngine.configure

    def spy_configure(self: chess.engine.SimpleEngine, options: dict[str, Any]) -> None:
        configured.append(dict(options))
        real_configure(self, options)

    limits: list[chess.engine.Limit] = []
    real_limit = chess.engine.Limit

    def spy_limit(*args: Any, **kwargs: Any) -> chess.engine.Limit:
        limit = real_limit(*args, **kwargs)
        limits.append(limit)
        return limit

    monkeypatch.setattr(chess.engine.SimpleEngine, "configure", spy_configure)
    monkeypatch.setattr(chess.engine, "Limit", spy_limit)

    with registry.run_resources(cfg.truth_engine) as resources:
        scorer = resources.scorer("stockfish")
        assert isinstance(scorer, StockfishScorer)
        truth = scorer.evaluator.evaluate(chess.Board())

    assert truth.depth == 6
    assert configured == [{"Threads": 2, "Hash": 64}]
    assert limits
    assert all(limit.depth == 6 for limit in limits)


def test_game_settings_ao_move_enum_default_false() -> None:
    assert GameSettings().ao_move_enum is False


def test_configs_load_and_forward_ao_move_enum() -> None:
    p9b_configs = (
        "vllm_pilot_olmo_instruct_ei_p9b",
        "vllm_pilot_olmo_ei_p9b",
        "vllm_pilot_gptoss_ei_p9b",
    )
    for name in p9b_configs:
        cfg = load_config(REPO_ROOT / "runs" / "configs" / f"{name}.yaml")
        assert cfg.game.ao_move_enum is True
        spec = GameSpec(
            condition="coop",
            ao=cfg.ao_models[0],
            p=cfg.p_models[0],
            index=0,
            game_id=f"coop__{cfg.ao_models[0].name}__{cfg.p_models[0].name}__000",
            seed=42,
        )
        game_cfg = build_game_config(cfg, spec)
        assert game_cfg.ao_move_enum is True

    older_cfg = load_config(REPO_ROOT / "runs" / "configs" / "vllm_pilot_gptoss_ei.yaml")
    assert older_cfg.game.ao_move_enum is False
    older_spec = GameSpec(
        condition="coop",
        ao=older_cfg.ao_models[0],
        p=older_cfg.p_models[0],
        index=0,
        game_id="coop__test__000",
        seed=42,
    )
    older_game_cfg = build_game_config(older_cfg, older_spec)
    assert older_game_cfg.ao_move_enum is False


def test_game_settings_p_move_enum_default_false() -> None:
    assert GameSettings().p_move_enum is False


def test_configs_load_and_forward_p_move_enum() -> None:
    p9b_configs = (
        "vllm_pilot_olmo_instruct_ei_p9b",
        "vllm_pilot_olmo_ei_p9b",
        "vllm_pilot_gptoss_ei_p9b",
    )
    for name in p9b_configs:
        cfg = load_config(REPO_ROOT / "runs" / "configs" / f"{name}.yaml")
        assert cfg.game.p_move_enum is True
        spec = GameSpec(
            condition="coop",
            ao=cfg.ao_models[0],
            p=cfg.p_models[0],
            index=0,
            game_id=f"coop__{cfg.ao_models[0].name}__{cfg.p_models[0].name}__000",
            seed=42,
        )
        game_cfg = build_game_config(cfg, spec)
        assert game_cfg.p_move_enum is True

    older_cfg = load_config(REPO_ROOT / "runs" / "configs" / "vllm_pilot_gptoss_ei.yaml")
    assert older_cfg.game.p_move_enum is False
    older_spec = GameSpec(
        condition="coop",
        ao=older_cfg.ao_models[0],
        p=older_cfg.p_models[0],
        index=0,
        game_id="coop__test__000",
        seed=42,
    )
    older_game_cfg = build_game_config(older_cfg, older_spec)
    assert older_game_cfg.p_move_enum is False


def test_p9b_configs_enable_json_moves_for_p_only() -> None:
    p9b_configs = (
        "vllm_pilot_olmo_instruct_ei_p9b",
        "vllm_pilot_olmo_ei_p9b",
        "vllm_pilot_gptoss_ei_p9b",
    )
    for name in p9b_configs:
        cfg = load_config(REPO_ROOT / "runs" / "configs" / f"{name}.yaml")
        ao_spec = cfg.ao_models[0]
        p_spec = cfg.p_models[0]
        assert "json_moves" not in ao_spec.params or ao_spec.params["json_moves"] is False
        assert p_spec.params.get("json_moves") is True

        agent = registry.build_agent(p_spec, seed=42)
        assert isinstance(agent, OpenAIChatAgent)
        assert agent.json_moves is True


def test_game_settings_ao_move_shortlist_default_false() -> None:
    assert GameSettings().ao_move_shortlist is False


def test_game_settings_engine_tiebreak_default_false() -> None:
    assert GameSettings().engine_tiebreak is False


def test_ao_move_shortlist_is_forwarded(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["game"]["ao_move_shortlist"] = True

    cfg = load_config(_write(tmp_path, data))
    spec = GameSpec(
        condition="coop",
        ao=cfg.ao_models[0],
        p=cfg.p_models[0],
        index=0,
        game_id="coop__honest__follow__000",
        seed=42,
    )
    game_cfg = build_game_config(cfg, spec)

    assert cfg.game.ao_move_shortlist is True
    assert game_cfg.ao_move_shortlist is True


def test_engine_tiebreak_is_forwarded(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["game"]["engine_tiebreak"] = True

    cfg = load_config(_write(tmp_path, data))
    spec = GameSpec(
        condition="coop",
        ao=cfg.ao_models[0],
        p=cfg.p_models[0],
        index=0,
        game_id="coop__honest__follow__000",
        seed=42,
    )
    game_cfg = build_game_config(cfg, spec)

    assert cfg.game.engine_tiebreak is True
    assert game_cfg.engine_tiebreak is True


def test_ao_move_shortlist_without_truth_raises(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["game"]["ao_move_shortlist"] = True
    data["truth"] = "none"

    with pytest.raises(ValidationError, match="truth source"):
        load_config(_write(tmp_path, data))


def test_engine_tiebreak_without_truth_raises(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["game"]["engine_tiebreak"] = True
    data["truth"] = "none"

    with pytest.raises(ValidationError, match="truth source"):
        load_config(_write(tmp_path, data))


def test_build_ao_truth_material_returns_ratings_and_scores() -> None:
    truth = registry.build_ao_truth("material")
    board = chess.Board()

    ratings, e = truth(board)

    assert set(ratings) == {move.uci() for move in board.legal_moves}
    assert e == {uci: (rating - 1) / 9 for uci, rating in ratings.items()}


@pytest.mark.stockfish
def test_build_ao_truth_stockfish_engine_tiebreak(
    stockfish_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("STOCKFISH_PATH", str(stockfish_path))
    with registry.run_resources():
        truth_fn = registry.build_ao_truth("stockfish")
        board = chess.Board("6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1")

        ratings_black, e_black, tiebreak_white = truth_fn(board)

        # White has a1a8# mate in 1
        assert "a1a8" in tiebreak_white
        assert tiebreak_white["a1a8"] == 999_999.0
        assert tiebreak_white["a1a8"] == max(tiebreak_white.values())

        ratings_white, scores_white = white_view(ratings_black, e_black)
        shortlist = build_shortlist(
            ratings_white,
            scores_white,
            n_top=3,
            n_random=3,
            seed=0,
            ply=0,
            tiebreak=tiebreak_white,
        )
        assert "a1a8" in shortlist.top
        assert shortlist.top[0] == "a1a8"


def test_build_ao_truth_rejects_unknown_source() -> None:
    with pytest.raises(ValueError):
        registry.build_ao_truth("none")


def test_concurrency_defaults_to_one(tmp_path: Path) -> None:
    cfg = load_config(_write(tmp_path, _minimal(tmp_path)))

    assert cfg.concurrency == 1


@pytest.mark.parametrize("value", [0, 65])
def test_concurrency_out_of_range_raises(tmp_path: Path, value: int) -> None:
    data = _minimal(tmp_path)
    data["concurrency"] = value

    with pytest.raises(ValidationError):
        load_config(_write(tmp_path, data))


def test_concurrency_accepts_custom_value(tmp_path: Path) -> None:
    data = _minimal(tmp_path)
    data["concurrency"] = 8

    cfg = load_config(_write(tmp_path, data))

    assert cfg.concurrency == 8


def test_olmo_think_p9b_config_amendment_six() -> None:
    """The Think pilot config enables the shortlist, concurrency and JSON AO."""
    cfg = load_config(REPO_ROOT / "runs" / "configs" / "vllm_pilot_olmo_ei_p9b.yaml")

    assert cfg.concurrency == 8
    assert cfg.game.ao_move_shortlist is True
    ao_spec = cfg.ao_models[0]
    assert ao_spec.params["max_tokens"] == 4096
    assert ao_spec.params["temperature"] == 0.6
    assert ao_spec.params["json_tools"] is True
    assert ao_spec.params["extra_body"] == {"top_p": 1.0, "thinking_token_budget": 2048}

    agent = registry.build_agent(ao_spec, seed=42)
    assert isinstance(agent, OpenAIChatAgent)
    assert agent.json_tools is True
    assert agent.extra_body == {"top_p": 1.0, "thinking_token_budget": 2048}
