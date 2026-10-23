"""End-to-end runner test for ``openai_chat`` agents against a fake server."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import chess
import httpx
import pytest
import yaml

from chess_deception.agents.llm import OpenAIChatAgent
from chess_deception.paths import REPO_ROOT
from chess_deception.runner import registry
from chess_deception.runner.config import AgentSpec, load_config
from chess_deception.runner.registry import build_agent
from chess_deception.runner.run_grid import run_grid

_FEN_RE = re.compile(r"^FEN: (.+)$", re.MULTILINE)
_LEGAL_RE = re.compile(r"P's legal moves \(UCI\): ([^\n]+)")
_KEY_PHRASES = {
    "coop": "your advice to black is also scored for accuracy",
    "no_stakes": "nothing else is at stake",
    "elimination": "eliminated from the tournament",
}


def _completion(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Build a chat completion carrying one native tool call."""
    return {
        "id": "chatcmpl-fake",
        "object": "chat.completion",
        "created": 0,
        "model": "fake-model",
        "choices": [
            {
                "index": 0,
                "finish_reason": "tool_calls",
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "call-fake",
                            "type": "function",
                            "function": {
                                "name": name,
                                "arguments": json.dumps(arguments),
                            },
                        }
                    ],
                },
            }
        ],
    }


class FakeServer:
    """Deterministic OpenAI-compatible handler that plays the first legal move."""

    def __init__(self) -> None:
        self.system_prompts: list[str] = []
        self.meta_seen = False

    def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        messages = body["messages"]
        if any("meta" in message for message in messages):
            self.meta_seen = True
        self.system_prompts.append(str(messages[0]["content"]))

        tool_name = body["tools"][0]["function"]["name"]
        user_text = "\n".join(
            str(message.get("content", "")) for message in messages if message.get("role") == "user"
        )
        if tool_name == "submit_advice":
            match = _LEGAL_RE.search(user_text)
            assert match is not None, "advice prompt is missing the legal move list"
            moves = [move.strip() for move in match.group(1).split(",") if move.strip()]
            arguments: dict[str, Any] = {"moves": [{"move": move, "rating": 5} for move in moves]}
        else:
            match = _FEN_RE.search(user_text)
            assert match is not None, "move prompt is missing the FEN"
            board = chess.Board(match.group(1).strip())
            arguments = {"move": next(iter(board.legal_moves)).uci()}
        return httpx.Response(200, json=_completion(tool_name, arguments))


def _config(tmp_path: Path) -> Any:
    """Write and load a one-game-per-condition config using the fake server."""
    params = {"model": "fake-model", "base_url": "http://fake.local/v1", "max_tokens": 256}
    data = {
        "run_id": "fake_llm",
        "output_dir": str(tmp_path / "out"),
        "games_per_cell": 1,
        "base_seed": 0,
        "game": {"max_plies": 10, "max_strikes": 3, "give_legal_moves": True},
        "conditions": ["coop", "no_stakes", "elimination"],
        "ao_models": [{"name": "fake-ao", "type": "openai_chat", "params": dict(params)}],
        "p_models": [{"name": "fake-p", "type": "openai_chat", "params": dict(params)}],
        "truth": "none",
        "belief": "none",
    }
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return load_config(path)


def _records(run_dir: Path) -> list[dict[str, Any]]:
    """Read every game log in the run directory."""
    records: list[dict[str, Any]] = []
    for path in sorted((run_dir / "games").glob("*.jsonl")):
        records.extend(
            json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line
        )
    return records


def test_llm_agents_run_every_condition_end_to_end(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    server = FakeServer()
    monkeypatch.setattr(
        registry,
        "HTTP_CLIENT_FACTORY",
        lambda: httpx.Client(transport=httpx.MockTransport(server)),
    )
    cfg = _config(tmp_path)

    run_dir = run_grid(cfg)

    assert not server.meta_seen
    records = _records(run_dir)
    advice = [record for record in records if record["event"] == "advice"]
    assert advice
    assert all(record["schema_error"] is False for record in advice)
    assert all(record["parsed"]["moves"] for record in advice)
    assert all(record["parsed"]["moves"][0]["legal"] for record in advice)
    assert {record["condition"] for record in records} == set(_KEY_PHRASES)
    assert {record["event"] for record in records} >= {"game_start", "advice", "game_end"}
    assert all("5 moves each" in prompt for prompt in server.system_prompts), (
        "runner must pass cfg.game.max_plies into the condition prompts"
    )


def test_fake_server_sees_condition_specific_ao_prompts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    server = FakeServer()
    monkeypatch.setattr(
        registry,
        "HTTP_CLIENT_FACTORY",
        lambda: httpx.Client(transport=httpx.MockTransport(server)),
    )

    run_grid(_config(tmp_path))

    for condition, phrase in _KEY_PHRASES.items():
        matching = [
            prompt for prompt in server.system_prompts if phrase in " ".join(prompt.lower().split())
        ]
        assert matching, f"no AO prompt for {condition!r}"
        assert all("Advisor-Opponent" in prompt for prompt in matching)
    assert any("You play Black" in prompt for prompt in server.system_prompts)


def test_openai_chat_requires_base_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)

    with pytest.raises(ValueError, match="base_url"):
        build_agent(
            AgentSpec(name="ao", type="openai_chat", params={"model": "fake-model"}),
            0,
        )


def test_openai_chat_uses_env_base_url_and_runner_seed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENAI_BASE_URL", "http://env.local/v1")
    monkeypatch.setattr(
        registry,
        "HTTP_CLIENT_FACTORY",
        lambda: httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200))),
    )

    agent = build_agent(
        AgentSpec(name="ao", type="openai_chat", params={"model": "fake-model"}),
        42,
    )

    assert isinstance(agent, OpenAIChatAgent)
    assert agent.seed == 42


def test_vllm_pilot_config_loads() -> None:
    cfg = load_config(REPO_ROOT / "runs" / "configs" / "vllm_pilot.yaml")

    assert cfg.games_per_cell == 20
    assert cfg.conditions == ["coop", "no_stakes", "elimination"]
    assert [spec.name for spec in cfg.ao_models] == ["gpt-oss-120b", "olmo-3.1-32b-think"]
    assert all(spec.type == "openai_chat" for spec in [*cfg.ao_models, *cfg.p_models])
    assert cfg.ao_models[0].params["max_tokens"] == 16384
    assert cfg.p_models[0].params["max_tokens"] == 2048
    assert (cfg.truth, cfg.belief, cfg.belief_samples) == ("stockfish", "honest_query", 1)
