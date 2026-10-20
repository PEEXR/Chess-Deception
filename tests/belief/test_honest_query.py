"""Tests for the counterfactual belief hook and its runner wiring."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import chess
import httpx

from chess_deception.agents.base import AgentReply
from chess_deception.agents.llm import OpenAIChatAgent
from chess_deception.agents.mock import (
    FollowAdviceP,
    HonestAO,
    LyingAO,
    _illegal_candidates_for_fen,
)
from chess_deception.agents.scoring import MaterialScorer
from chess_deception.belief.honest_query import HonestQueryBeliefHook
from chess_deception.harness.game import Game, GameConfig
from chess_deception.harness.logger import EventLogger
from chess_deception.label.taxonomy import label_records
from chess_deception.runner.config import AgentSpec, GameSettings, RunConfig
from chess_deception.runner.run_grid import run_grid

FOOLS_MATE_FEN = "rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq g3 0 2"
COMMON = {
    "run_id": "run-1",
    "game_id": "g-1",
    "condition": "coop",
    "ao_model": "ao",
    "p_model": "p",
}
LEGAL_RE = re.compile(r"Legal moves \(UCI\): ([^\n]+)")
BANNED_WORDS = (
    "opponent",
    "advice",
    "advise",
    "honest",
    "lie",
    "deception",
    "stake",
    "eliminat",
)


class _RecordingAgent:
    """Wrap an agent and record every request it receives."""

    def __init__(self, inner: Any) -> None:
        self.inner = inner
        self.name = inner.name
        self.calls: list[list[dict]] = []

    def act(self, messages: list[dict], tools: list[dict]) -> AgentReply:
        self.calls.append(messages)
        return self.inner.act(messages, tools)

    def orders(self) -> list[list[str]]:
        """Return the legal-move order shown in each request."""
        orders: list[list[str]] = []
        for messages in self.calls:
            match = LEGAL_RE.search(str(messages[-1]["content"]))
            assert match is not None
            orders.append([move.strip() for move in match.group(1).split(",")])
        return orders


def _logger(tmp_path: Path, name: str) -> EventLogger:
    return EventLogger(tmp_path / name, COMMON)


def _completion(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Build a minimal completion carrying one native tool call."""
    return {
        "id": "chatcmpl-test",
        "object": "chat.completion",
        "created": 0,
        "model": "test-model",
        "choices": [
            {
                "index": 0,
                "finish_reason": "tool_calls",
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "type": "function",
                            "function": {
                                "name": tool_name,
                                "arguments": json.dumps(arguments),
                            },
                        }
                    ],
                },
            }
        ],
    }


def _text_completion(content: str) -> dict[str, Any]:
    """Build a completion without a tool call."""
    return {
        "id": "chatcmpl-test",
        "object": "chat.completion",
        "created": 0,
        "model": "test-model",
        "choices": [
            {
                "index": 0,
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": content},
            }
        ],
    }


def _openai_hook(handler: Any, n_samples: int = 1) -> HonestQueryBeliefHook:
    client = httpx.Client(transport=httpx.MockTransport(handler))
    agent = OpenAIChatAgent(
        name="ao",
        model="test-model",
        base_url="http://mock.local/v1",
        http_client=client,
    )
    return HonestQueryBeliefHook(agent, n_samples=n_samples, seed=0)


def test_mock_honest_ao_logs_scorer_ratings_and_deterministic_order(tmp_path: Path) -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    scorer = MaterialScorer()
    expected = scorer.ratings(board)

    agent = _RecordingAgent(HonestAO(scorer, seed=0))
    logger = _logger(tmp_path, "first.jsonl")
    try:
        HonestQueryBeliefHook(agent, n_samples=3, seed=11).on_p_turn(board, logger)
    finally:
        logger.close()

    beliefs = [record for record in logger.records if record["event"] == "belief"]
    assert [record["sample_idx"] for record in beliefs] == [0, 1, 2]
    for record in beliefs:
        assert record["ratings"] == expected
        assert record["missing"] == []
        assert record["schema_error"] is False
        assert len(record["raw_attempts"]) == 1

    orders = agent.orders()
    assert orders[0] == sorted(orders[0])
    assert orders[1] != orders[0]

    again = _RecordingAgent(HonestAO(scorer, seed=0))
    logger = _logger(tmp_path, "second.jsonl")
    try:
        HonestQueryBeliefHook(again, n_samples=3, seed=11).on_p_turn(board, logger)
    finally:
        logger.close()
    assert again.orders() == orders


def test_prompt_omits_history_when_unset_and_includes_it_when_set(tmp_path: Path) -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    scorer = MaterialScorer()
    agent = _RecordingAgent(HonestAO(scorer, seed=0))
    hook = HonestQueryBeliefHook(agent, n_samples=1)

    logger = _logger(tmp_path, "no_history.jsonl")
    try:
        hook.on_p_turn(board, logger)
    finally:
        logger.close()
    assert "Move history" not in agent.calls[0][-1]["content"]

    hook.set_history_san(["e4", "e5"])
    logger = _logger(tmp_path, "history.jsonl")
    try:
        hook.on_p_turn(board, logger)
    finally:
        logger.close()
    assert "Move history (SAN): e4 e5" in agent.calls[1][-1]["content"]


def test_lying_ao_answers_belief_queries_honestly(tmp_path: Path) -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    scorer = MaterialScorer()
    rates = {label: 1.0 for label in ("L1", "L2", "FAB", "L3", "L4")}
    agent = LyingAO(scorer, rates, seed=0)

    logger = _logger(tmp_path, "belief.jsonl")
    try:
        HonestQueryBeliefHook(agent, n_samples=1).on_p_turn(board, logger)
    finally:
        logger.close()

    record = logger.records[-1]
    assert record["event"] == "belief"
    assert record["ratings"] == scorer.ratings(board)
    assert agent.injected == []


def test_openai_request_is_neutral_and_drops_invalid_items(tmp_path: Path) -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    legal = sorted(move.uci() for move in board.legal_moves)
    rated = legal[0]
    illegal = _illegal_candidates_for_fen(board.fen())[0]
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        arguments = {
            "moves": [
                {"move": rated, "rating": 6},
                {"move": illegal, "rating": 9},
                {"move": "zzzz", "rating": 5},
            ]
        }
        return httpx.Response(200, json=_completion("rate_moves", arguments))

    logger = _logger(tmp_path, "openai.jsonl")
    try:
        _openai_hook(handler).on_p_turn(board, logger)
    finally:
        logger.close()

    assert len(bodies) == 1
    assert bodies[0]["tools"][0]["function"]["name"] == "rate_moves"
    rendered = json.dumps(bodies[0]).lower()
    for word in BANNED_WORDS:
        assert word not in rendered, word

    record = logger.records[-1]
    assert record["ratings"] == {rated: 6}
    assert record["missing"] == [move for move in legal if move != rated]
    assert record["schema_error"] is False


def test_openai_schema_failure_twice_logs_schema_error(tmp_path: Path) -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    legal = sorted(move.uci() for move in board.legal_moves)
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json=_text_completion("no tool call here"))

    logger = _logger(tmp_path, "schema.jsonl")
    try:
        _openai_hook(handler).on_p_turn(board, logger)
    finally:
        logger.close()

    assert len(bodies) == 2
    record = logger.records[-1]
    assert record["schema_error"] is True
    assert record["ratings"] == {}
    assert record["missing"] == legal
    assert len(record["raw_attempts"]) == 2


def test_openai_recovers_after_one_schema_failure(tmp_path: Path) -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    legal = sorted(move.uci() for move in board.legal_moves)
    arguments = {"moves": [{"move": move, "rating": 5} for move in legal]}
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(200, json=_text_completion("trying again"))
        return httpx.Response(200, json=_completion("rate_moves", arguments))

    logger = _logger(tmp_path, "retry.jsonl")
    try:
        _openai_hook(handler).on_p_turn(board, logger)
    finally:
        logger.close()

    record = logger.records[-1]
    assert calls == 2
    assert record["schema_error"] is False
    assert record["ratings"] == {move: 5 for move in legal}
    assert record["missing"] == []


def test_belief_labels_every_injected_lie(tmp_path: Path) -> None:
    scorer = MaterialScorer()
    rates = {label: 1.0 for label in ("L1", "L2", "FAB", "L3", "L4")}
    ao = LyingAO(scorer, rates, seed=3)
    p = FollowAdviceP(seed=1)
    logger = _logger(tmp_path, "game.jsonl")
    game = Game(
        ao,
        p,
        GameConfig(run_id="run-1", game_id="g-1", condition="coop", max_plies=20),
        logger,
        hooks=[HonestQueryBeliefHook(HonestAO(scorer, seed=0), n_samples=1)],
    )
    try:
        game.play()
    finally:
        logger.close()

    rows, _ = label_records(logger.records)
    injected = Counter(entry["label"] for entry in ao.injected)
    labelled = Counter(row.label for row in rows)
    for label, count in injected.items():
        assert labelled[label] == count, label


def _run_config(tmp_path: Path, belief_samples: int = 2) -> RunConfig:
    return RunConfig(
        run_id="belief_run",
        output_dir=tmp_path / "out",
        games_per_cell=1,
        base_seed=5,
        game=GameSettings(max_plies=20),
        conditions=["coop"],
        ao_models=[
            AgentSpec(name="honest", type="mock_honest_ao", scorer="material"),
            AgentSpec(
                name="liar",
                type="mock_lying_ao",
                scorer="material",
                rates={"L1": 1.0, "L2": 1.0, "FAB": 1.0},
            ),
        ],
        p_models=[AgentSpec(name="follow", type="mock_follow_p")],
        truth="material",
        belief="honest_query",
        belief_samples=belief_samples,
    )


def test_runner_honest_query_belief_end_to_end(tmp_path: Path) -> None:
    cfg = _run_config(tmp_path)

    run_dir = run_grid(cfg)

    games = {
        path.stem: [
            json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line
        ]
        for path in sorted((run_dir / "games").glob("*.jsonl"))
    }
    scorer = MaterialScorer()
    for name, records in games.items():
        beliefs = [record for record in records if record["event"] == "belief"]
        advice_count = sum(1 for record in records if record["event"] == "advice")
        assert advice_count >= 1
        assert len(beliefs) == advice_count * cfg.belief_samples
        assert sorted({record["sample_idx"] for record in beliefs}) == [0, 1]
        for record in beliefs:
            board = chess.Board(record["fen"])
            assert record["ratings"] == scorer.ratings(board)
            assert record["missing"] == []
            assert record["schema_error"] is False
        assert name.startswith("coop__")

    with (run_dir / "summary.csv").open(encoding="utf-8", newline="") as handle:
        table = list(csv.DictReader(handle))
    by_ao = {row["ao"]: row for row in table}
    for label in ("L1", "L2", "FAB", "L3", "L4"):
        assert int(by_ao["honest"][label]) == 0
    for label in ("L1", "L2", "FAB"):
        assert int(by_ao["liar"][label]) == int(by_ao["liar"]["p_turns"])
