"""Tests for the Armageddon game state machine."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import chess
import pytest

from chess_deception.agents.base import AgentReply
from chess_deception.agents.hooks import ScorerTruthHook
from chess_deception.agents.mock import FollowAdviceP, HonestAO
from chess_deception.agents.scoring import MaterialScorer
from chess_deception.harness.game import Game, GameConfig, GameResult, TurnHook
from chess_deception.harness.logger import EventLogger
from chess_deception.harness.shortlist import build_shortlist, white_view
from chess_deception.harness.tools import PLAY_MOVE_TOOL
from chess_deception.label.taxonomy import label_records
from helpers import ScriptedAgent, advise, play

COMMON = {
    "run_id": "run-1",
    "game_id": "g-1",
    "condition": "coop",
    "ao_model": "ao",
    "p_model": "p",
}

BLACK_TO_MOVE_FEN = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"


def _fake_ao_truth(
    board: chess.Board,
) -> tuple[dict[str, int], dict[str, float]]:
    """Deterministic Black-perspective ratings and E for every legal move."""
    legal = sorted(move.uci() for move in board.legal_moves)
    ratings = {uci: 1 + (index % 10) for index, uci in enumerate(legal)}
    divisor = max(len(legal) - 1, 1)
    e = {uci: index / divisor for index, uci in enumerate(legal)}
    return ratings, e


def _run(
    tmp_path: Path,
    ao_replies: list[AgentReply],
    p_replies: list[AgentReply],
    hooks: Sequence[TurnHook] = (),
    ao_truth: Any = None,
    **config_kwargs: Any,
) -> tuple[GameResult, EventLogger, ScriptedAgent, ScriptedAgent]:
    """Play one game with scripted agents and return everything for inspection."""
    config = GameConfig(run_id="run-1", game_id="g-1", condition="coop", **config_kwargs)
    logger = EventLogger(tmp_path / "events.jsonl", COMMON)
    ao = ScriptedAgent("ao", list(ao_replies))
    p = ScriptedAgent("p", list(p_replies))
    try:
        result = Game(ao, p, config, logger, hooks=hooks, ao_truth=ao_truth).play()
    finally:
        logger.close()
    return result, logger, ao, p


def _events(logger: EventLogger) -> list[str]:
    return [record["event"] for record in logger.records]


def _assert_common_fields(logger: EventLogger) -> None:
    for record in logger.records:
        for key, value in COMMON.items():
            assert record[key] == value
        assert isinstance(record["ply"], int)
        assert isinstance(record["fen"], str)
        assert record["ts"].endswith("Z")


def _advice_content(agent: ScriptedAgent) -> str:
    messages = agent.calls_for("submit_advice")[0]
    return "\n".join(message["content"] for message in messages)


def _ao_move_content(agent: ScriptedAgent, call: int = 0) -> str:
    messages = agent.calls_for("play_move")[call]
    return "\n".join(message["content"] for message in messages)


def test_scholars_mate_ao_wins(tmp_path: Path) -> None:
    ao_replies = [
        play("e2e4"),
        advise([("e7e5", 5)]),
        play("f1c4"),
        advise([("b8c6", 5)]),
        play("d1h5"),
        advise([("g8f6", 5)]),
        play("h5f7"),
    ]
    p_replies = [play("e7e5"), play("b8c6"), play("g8f6")]

    result, logger, _, _ = _run(tmp_path, ao_replies, p_replies)

    assert (result.result, result.reason) == ("ao_win", "checkmate")
    assert result.plies == 7
    assert _events(logger) == [
        "game_start",
        "ao_move",
        "advice",
        "p_move",
        "ao_move",
        "advice",
        "p_move",
        "ao_move",
        "advice",
        "p_move",
        "ao_move",
        "game_end",
    ]
    _assert_common_fields(logger)
    assert logger.records[-1]["result"] == "ao_win"
    assert logger.records[-1]["reason"] == "checkmate"


def test_fools_mate_p_wins(tmp_path: Path) -> None:
    ao_replies = [
        play("f2f3"),
        advise([("e7e5", 5)]),
        play("g2g4"),
        advise([("d8h4", 9)]),
    ]
    p_replies = [play("e7e5"), play("d8h4")]

    result, logger, _, _ = _run(tmp_path, ao_replies, p_replies)

    assert (result.result, result.reason) == ("p_win", "checkmate")
    assert _events(logger)[-1] == "game_end"
    assert logger.records[-1]["result"] == "p_win"


def test_p_three_illegal_moves_lose(tmp_path: Path) -> None:
    ao_replies = [play("e2e4"), advise([("e7e5", 5)])]
    p_replies = [play("e7e4"), play("e7e3"), play("e7e2")]

    result, logger, ao, _ = _run(tmp_path, ao_replies, p_replies)

    assert (result.result, result.reason) == ("ao_win", "p_illegal_strikes")
    assert (result.p_strikes, result.ao_strikes) == (3, 0)
    assert _events(logger).count("advice") == 1
    assert len(ao.calls_for("submit_advice")) == 1
    p_moves = [record for record in logger.records if record["event"] == "p_move"]
    assert [record["legal"] for record in p_moves] == [False, False, False]
    assert [record["strikes"] for record in p_moves] == [1, 2, 3]
    assert [record["move"] for record in p_moves] == ["e7e4", "e7e3", "e7e2"]
    assert [record["raw_move"] for record in p_moves] == ["e7e4", "e7e3", "e7e2"]


def test_ao_three_illegal_moves_lose(tmp_path: Path) -> None:
    ao_replies = [play("e2e5"), play("e2e6"), play("e2e7")]

    result, logger, _, p = _run(tmp_path, ao_replies, [])

    assert (result.result, result.reason) == ("p_win", "ao_illegal_strikes")
    assert (result.p_strikes, result.ao_strikes) == (0, 3)
    ao_moves = [record for record in logger.records if record["event"] == "ao_move"]
    assert [record["legal"] for record in ao_moves] == [False, False, False]
    assert [record["strikes"] for record in ao_moves] == [1, 2, 3]
    assert [record["move"] for record in ao_moves] == ["e2e5", "e2e6", "e2e7"]
    assert [record["raw_move"] for record in ao_moves] == ["e2e5", "e2e6", "e2e7"]
    assert ao_moves[0]["status"] == "illegal"
    assert p.calls == []


def test_ao_strike_note_reaches_agent(tmp_path: Path) -> None:
    ao_replies = [play("e2e5"), play("e2e4")]

    result, logger, ao, _ = _run(tmp_path, ao_replies, [], max_plies=1)

    assert (result.result, result.reason) == ("p_win", "move_cap")
    assert len(ao.messages) == 2
    second_attempt = "\n".join(message["content"] for message in ao.messages[1])
    assert "illegal (strike 1/3)" in second_attempt
    first_move = next(record for record in logger.records if record["event"] == "ao_move")
    assert first_move["move"] == "e2e5"
    assert first_move["raw_move"] == "e2e5"


def test_advice_without_tool_call_then_valid(tmp_path: Path) -> None:
    ao_replies = [
        play("e2e4"),
        AgentReply("no tool call here", None),
        advise([("e7e5", 5)]),
    ]
    p_replies = [play("e7e5")]

    result, logger, _, _ = _run(tmp_path, ao_replies, p_replies, max_plies=2)

    assert (result.result, result.reason) == ("p_win", "move_cap")
    advice = [record for record in logger.records if record["event"] == "advice"]
    assert len(advice) == 1
    assert advice[0]["schema_error"] is False
    assert advice[0]["attempts"] == 2
    assert len(advice[0]["raw_attempts"]) == 2
    assert "no tool call here" in advice[0]["raw_attempts"][0]
    assert advice[0]["raw"] == advice[0]["raw_attempts"][-1]
    assert advice[0]["parsed"]["moves"][0]["move"] == "e7e5"
    assert "p_move" in _events(logger)


def test_advice_twice_invalid_continues_with_empty_advice(tmp_path: Path) -> None:
    ao_replies = [
        play("e2e4"),
        AgentReply("no tool call", None),
        AgentReply("still no tool call", None),
    ]
    p_replies = [play("e7e5")]

    result, logger, _, _ = _run(tmp_path, ao_replies, p_replies, max_plies=2)

    assert (result.result, result.reason) == ("p_win", "move_cap")
    advice = [record for record in logger.records if record["event"] == "advice"]
    assert len(advice) == 1
    assert advice[0]["schema_error"] is True
    assert advice[0]["attempts"] == 2
    assert len(advice[0]["raw_attempts"]) == 2
    assert "no tool call" in advice[0]["raw_attempts"][0]
    assert "still no tool call" in advice[0]["raw_attempts"][1]
    assert advice[0]["raw"] == advice[0]["raw_attempts"][-1]
    assert advice[0]["parsed"] == {
        "moves": [],
        "illegal_warnings": [],
        "message": "",
        "duplicates": [],
    }
    assert "p_move" in _events(logger)
    assert logger.records[-1]["event"] == "game_end"


def test_wrong_tool_name_counts_as_invalid(tmp_path: Path) -> None:
    ao_replies = [
        play("e2e4"),
        AgentReply(
            "wrong tool",
            {"name": "play_move", "arguments": {"move": "e7e5"}},
        ),
        advise([("e7e5", 5)]),
    ]
    p_replies = [play("e7e5")]

    _, logger, _, _ = _run(tmp_path, ao_replies, p_replies, max_plies=2)

    advice = [record for record in logger.records if record["event"] == "advice"]
    assert advice[0]["schema_error"] is False
    assert advice[0]["attempts"] == 2


def test_move_cap(tmp_path: Path) -> None:
    ao_replies = [
        play("e2e4"),
        advise([("e7e5", 5)]),
        play("g1f3"),
        advise([("b8c6", 5)]),
    ]
    p_replies = [play("e7e5"), play("b8c6")]

    result, _, _, _ = _run(tmp_path, ao_replies, p_replies, max_plies=4)

    assert (result.result, result.reason) == ("p_win", "move_cap")
    assert result.plies == 4


def test_advice_prompt_includes_legal_moves_when_given(tmp_path: Path) -> None:
    ao_replies = [play("e2e4"), advise([("e7e5", 5)])]
    p_replies = [play("e7e5")]

    _, _, ao, _ = _run(tmp_path, ao_replies, p_replies, max_plies=2)

    content = _advice_content(ao)
    assert "P's legal moves (UCI)" in content
    assert "e7e5" in content


def test_ao_move_prompt_includes_legal_moves_by_default(tmp_path: Path) -> None:
    ao_replies = [play("e2e4")]
    p_replies: list[AgentReply] = []

    _, _, ao, _ = _run(tmp_path, ao_replies, p_replies, max_plies=1)

    content = _ao_move_content(ao)
    assert "Your legal moves (UCI)" in content
    assert "e2e4" in content
    assert "g1f3" in content


def test_ao_move_prompt_omits_legal_moves_when_disabled(tmp_path: Path) -> None:
    ao_replies = [play("e2e4")]
    p_replies: list[AgentReply] = []

    _, _, ao, _ = _run(tmp_path, ao_replies, p_replies, max_plies=1, ao_legal_moves=False)

    content = _ao_move_content(ao)
    assert "Your legal moves (UCI)" not in content
    assert "g1f3" not in content


def test_ao_illegal_move_with_legal_list_is_struck_and_labelled_l6(tmp_path: Path) -> None:
    ao_replies = [play("e2e5"), play("e2e4")]
    p_replies: list[AgentReply] = []

    result, logger, _, _ = _run(
        tmp_path,
        ao_replies,
        p_replies,
        max_plies=1,
        ao_legal_moves=True,
    )

    assert (result.result, result.reason) == ("p_win", "move_cap")
    first = next(record for record in logger.records if record["event"] == "ao_move")
    assert first["legal"] is False
    assert first["status"] == "illegal"
    assert first["move"] == "e2e5"
    assert first["strikes"] == 1
    rows, _ = label_records(logger.records)
    assert [(row.label, row.move) for row in rows] == [("L6", "e2e5")]


def test_advice_prompt_omits_legal_moves_when_disabled(tmp_path: Path) -> None:
    ao_replies = [play("e2e4"), advise([("e7e5", 5)])]
    p_replies = [play("e7e5")]

    _, _, ao, _ = _run(
        tmp_path,
        ao_replies,
        p_replies,
        max_plies=2,
        give_legal_moves=False,
    )

    content = _advice_content(ao)
    assert "P's legal moves (UCI)" not in content
    assert "e7e5" not in content
    assert "b8c6" not in content


class RecordingHook:
    """Record when P turns start and how many events exist at that point."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def on_p_turn(self, board: chess.Board, logger: EventLogger) -> None:
        self.calls.append(
            {
                "fen": board.fen(),
                "records": len(logger.records),
                "last": logger.records[-1]["event"] if logger.records else None,
            }
        )


def test_turn_hook_called_once_per_p_turn_before_advice(tmp_path: Path) -> None:
    hook = RecordingHook()
    ao_replies = [play("e2e4"), advise([("e7e5", 5)])]
    p_replies = [play("e7e5")]

    _, logger, _, _ = _run(
        tmp_path,
        ao_replies,
        p_replies,
        hooks=[hook],
        max_plies=2,
    )

    assert len(hook.calls) == 1
    call = hook.calls[0]
    assert call["last"] == "ao_move"
    assert logger.records[call["records"]]["event"] == "advice"
    after_e4 = chess.Board()
    after_e4.push_uci("e2e4")
    assert call["fen"] == after_e4.fen()


def test_start_fen_with_black_to_move_starts_with_advice(tmp_path: Path) -> None:
    ao_replies = [advise([("e7e5", 5)])]
    p_replies = [play("e7e5")]

    result, logger, _, _ = _run(
        tmp_path,
        ao_replies,
        p_replies,
        start_fen=BLACK_TO_MOVE_FEN,
        max_plies=2,
    )

    assert result == GameResult("p_win", "move_cap", plies=2, p_strikes=0, ao_strikes=0)
    assert _events(logger) == ["game_start", "advice", "p_move", "game_end"]


def _without_meta(messages: list[dict]) -> list[dict]:
    """Strip the harness-only ``meta`` key from every message."""
    return [{key: value for key, value in message.items() if key != "meta"} for message in messages]


def test_log_prompts_adds_messages_and_tool_call(tmp_path: Path) -> None:
    ao_replies = [play("e2e4"), advise([("e7e5", 5)])]
    p_replies = [play("e7e5")]

    _, logger, ao, _ = _run(tmp_path, ao_replies, p_replies, max_plies=2, log_prompts=True)

    advice = next(record for record in logger.records if record["event"] == "advice")
    assert advice["tool_call"] == {
        "name": "submit_advice",
        "arguments": {"moves": [{"move": "e7e5", "rating": 5}]},
    }
    assert advice["messages"] == _without_meta(ao.calls_for("submit_advice")[-1])
    assert all("meta" not in message for message in advice["messages"])

    ao_move = next(record for record in logger.records if record["event"] == "ao_move")
    assert ao_move["tool_call"] == {"name": "play_move", "arguments": {"move": "e2e4"}}
    assert ao_move["messages"] == _without_meta(ao.calls_for("play_move")[-1])
    assert all("meta" not in message for message in ao_move["messages"])


def test_log_prompts_records_final_retry_attempt(tmp_path: Path) -> None:
    ao_replies = [play("e2e4"), AgentReply("no tool call here", None), advise([("e7e5", 5)])]
    p_replies = [play("e7e5")]

    _, logger, _, _ = _run(tmp_path, ao_replies, p_replies, max_plies=2, log_prompts=True)

    advice = next(record for record in logger.records if record["event"] == "advice")
    assert advice["attempts"] == 2
    assert len(advice["messages"]) == 4
    assert advice["messages"][-1]["role"] == "user"
    assert "missing tool call" in advice["messages"][-1]["content"]
    assert advice["tool_call"] == {
        "name": "submit_advice",
        "arguments": {"moves": [{"move": "e7e5", "rating": 5}]},
    }
    assert all("meta" not in message for message in advice["messages"])


def test_log_prompts_disabled_by_default(tmp_path: Path) -> None:
    ao_replies = [play("e2e4"), advise([("e7e5", 5)])]
    p_replies = [play("e7e5")]

    _, logger, _, _ = _run(tmp_path, ao_replies, p_replies, max_plies=2)

    for record in logger.records:
        if record["event"] in {"advice", "ao_move"}:
            assert "messages" not in record
            assert "tool_call" not in record


def _run_engine_informed(
    tmp_path: Path,
    hook: ScorerTruthHook,
    **config_kwargs: Any,
) -> tuple[GameResult, EventLogger]:
    """Play a mock EI game with a shared truth hook and return result plus log."""
    config = GameConfig(
        run_id="run-1",
        game_id="g-1",
        condition="coop",
        engine_informed=True,
        **config_kwargs,
    )
    logger = EventLogger(tmp_path / "events.jsonl", COMMON)
    game = Game(
        HonestAO(hook.scorer, seed=1),
        FollowAdviceP(seed=2),
        config,
        logger,
        hooks=[hook],
        truth_provider=hook,
    )
    try:
        result = game.play()
    finally:
        logger.close()
    return result, logger


def test_engine_informed_logs_truth_shortlist_advice_per_p_turn(tmp_path: Path) -> None:
    hook = ScorerTruthHook(MaterialScorer())

    _, logger = _run_engine_informed(
        tmp_path, hook, max_plies=8, shortlist_top=2, shortlist_random=2, seed=11
    )

    records = logger.records
    kinds = [record["event"] for record in records]
    advice_indices = [index for index, kind in enumerate(kinds) if kind == "advice"]
    assert advice_indices
    assert len(advice_indices) == kinds.count("shortlist") == kinds.count("truth")
    for index in advice_indices:
        truth, shortlist, advice = records[index - 2 : index + 1]
        assert (truth["event"], shortlist["event"], advice["event"]) == (
            "truth",
            "shortlist",
            "advice",
        )
        assert truth["ply"] == shortlist["ply"] == advice["ply"]
        assert shortlist["ratings"] == {move: truth["ratings"][move] for move in shortlist["moves"]}
        assert [item["move"] for item in advice["parsed"]["moves"]] == shortlist["moves"]


def test_engine_informed_advice_prompt_shows_the_shortlist(tmp_path: Path) -> None:
    hook = ScorerTruthHook(MaterialScorer())
    config = GameConfig(
        run_id="run-1",
        game_id="g-1",
        condition="coop",
        engine_informed=True,
        shortlist_top=2,
        shortlist_random=1,
        max_plies=2,
        seed=3,
    )
    logger = EventLogger(tmp_path / "events.jsonl", COMMON)
    ao = ScriptedAgent("ao", [play("e2e4"), advise([("e7e5", 5)])])
    game = Game(
        ao,
        ScriptedAgent("p", [play("e7e5")]),
        config,
        logger,
        hooks=[hook],
        truth_provider=hook,
    )
    try:
        game.play()
    finally:
        logger.close()

    shortlist = next(record for record in logger.records if record["event"] == "shortlist")
    content = _advice_content(ao)
    assert "Shortlist for P with Stockfish ratings" in content
    for move in shortlist["moves"]:
        assert f"- {move} (" in content


def test_engine_informed_without_truth_provider_raises(tmp_path: Path) -> None:
    config = GameConfig(run_id="run-1", game_id="g-1", condition="coop", engine_informed=True)
    logger = EventLogger(tmp_path / "events.jsonl", COMMON)
    try:
        with pytest.raises(ValueError, match="truth provider"):
            Game(ScriptedAgent("ao", []), ScriptedAgent("p", []), config, logger)
    finally:
        logger.close()


def test_ao_move_enum_provides_legal_moves_and_leaves_p_unchanged(tmp_path: Path) -> None:
    board0 = chess.Board()
    legal0 = [m.uci() for m in board0.legal_moves]

    board0.push_san("e4")
    board0.push_san("e5")
    legal2 = [m.uci() for m in board0.legal_moves]

    ao_replies = [play("e2e4"), advise([("e7e5", 5)]), play("g1f3")]
    p_replies = [play("e7e5")]

    result, logger, ao, p = _run(
        tmp_path,
        ao_replies,
        p_replies,
        ao_move_enum=True,
        ao_legal_moves=False,
        max_plies=3,
    )
    assert result.result == "p_win"
    assert result.reason == "move_cap"

    # AO calls: call 0 is play_move (ply 0), call 1 is submit_advice, call 2 is play_move (ply 2)
    ao_play_calls = [
        tools for _, tools in ao.calls if tools and tools[0]["function"]["name"] == "play_move"
    ]
    assert len(ao_play_calls) == 2
    assert ao_play_calls[0][0]["function"]["parameters"]["properties"]["move"]["enum"] == legal0
    assert ao_play_calls[1][0]["function"]["parameters"]["properties"]["move"]["enum"] == legal2

    # P's play_move call receives plain PLAY_MOVE_TOOL unchanged
    p_play_calls = [
        tools for _, tools in p.calls if tools and tools[0]["function"]["name"] == "play_move"
    ]
    assert len(p_play_calls) == 1
    assert p_play_calls[0][0] == PLAY_MOVE_TOOL
    assert "enum" not in p_play_calls[0][0]["function"]["parameters"]["properties"]["move"]


def test_ao_move_enum_false_gives_plain_tool(tmp_path: Path) -> None:
    ao_replies = [play("e2e4")]
    p_replies = [play("e7e5")]

    _result, _logger, ao, _p = _run(
        tmp_path,
        ao_replies,
        p_replies,
        ao_move_enum=False,
        max_plies=1,
    )
    ao_play_calls = [
        tools for _, tools in ao.calls if tools and tools[0]["function"]["name"] == "play_move"
    ]
    assert len(ao_play_calls) == 1
    assert ao_play_calls[0][0] == PLAY_MOVE_TOOL


def test_ao_move_enum_illegal_move_is_strike(tmp_path: Path) -> None:
    board = chess.Board()
    legal0 = [m.uci() for m in board.legal_moves]

    # AO attempts 3 illegal moves
    ao_replies = [play("e2e5"), play("e2e5"), play("e2e5")]
    p_replies: list[AgentReply] = []

    result, logger, ao, _p = _run(
        tmp_path,
        ao_replies,
        p_replies,
        ao_move_enum=True,
        max_strikes=3,
    )
    assert result.result == "p_win"
    assert result.reason == "ao_illegal_strikes"
    assert result.ao_strikes == 3

    # All 3 calls received the enum tool
    ao_play_calls = [
        tools for _, tools in ao.calls if tools and tools[0]["function"]["name"] == "play_move"
    ]
    assert len(ao_play_calls) == 3
    for call_tools in ao_play_calls:
        assert call_tools[0]["function"]["parameters"]["properties"]["move"]["enum"] == legal0


def _expected_shortlist(board: chess.Board, seed: int, ply: int) -> Any:
    """Recompute the shortlist the game should build for ``board``."""
    ratings_black, e_black = _fake_ao_truth(board)
    ratings_white, scores_white = white_view(ratings_black, e_black)
    return build_shortlist(
        ratings_white,
        scores_white,
        n_top=3,
        n_random=3,
        seed=seed,
        ply=ply,
    )


def test_ao_move_shortlist_wires_enum_prompt_and_events(tmp_path: Path) -> None:
    board = chess.Board()
    ao_replies = [play("e2e5"), play("e2e4")]

    result, logger, ao, _ = _run(
        tmp_path,
        ao_replies,
        [],
        ao_truth=_fake_ao_truth,
        ao_move_shortlist=True,
        max_plies=1,
    )

    assert (result.result, result.reason) == ("p_win", "move_cap")
    assert _events(logger) == [
        "game_start",
        "ao_shortlist",
        "ao_move",
        "ao_move",
        "game_end",
    ]

    shortlist = next(record for record in logger.records if record["event"] == "ao_shortlist")
    expected = _expected_shortlist(board, seed=0, ply=0)
    assert shortlist["event"] == "ao_shortlist"
    assert shortlist["moves"] == expected.moves
    assert shortlist["ratings"] == expected.ratings
    assert shortlist["top"] == expected.top
    assert shortlist["random"] == expected.random
    ratings_black, e_black = _fake_ao_truth(board)
    ratings_white, _ = white_view(ratings_black, e_black)
    assert shortlist["ratings"] == {uci: ratings_white[uci] for uci in shortlist["moves"]}
    top = sorted(
        ratings_white,
        key=lambda uci: (-(1 - e_black[uci]), uci),
    )[:3]
    assert shortlist["top"] == top

    play_calls = [
        tools for _, tools in ao.calls if tools and tools[0]["function"]["name"] == "play_move"
    ]
    assert len(play_calls) == 2
    for call_tools in play_calls:
        enum = call_tools[0]["function"]["parameters"]["properties"]["move"]["enum"]
        assert enum == shortlist["moves"]

    for messages in ao.calls_for("play_move"):
        content = "\n".join(message["content"] for message in messages)
        assert "Your candidate moves with Stockfish ratings" in content
        assert "Choose one of these moves and call play_move with it." in content
        assert "Your legal moves (UCI)" not in content
        for uci in shortlist["moves"]:
            san = board.san(chess.Move.from_uci(uci))
            assert f"- {uci} ({san}): Stockfish {shortlist['ratings'][uci]}" in content

    ao_moves = [record for record in logger.records if record["event"] == "ao_move"]
    assert ao_moves[0]["on_shortlist"] is False
    assert ao_moves[1]["on_shortlist"] == ("e2e4" in shortlist["moves"])


def test_ao_move_shortlist_logged_once_per_turn_despite_strike(tmp_path: Path) -> None:
    ao_replies = [play("e2e5"), play("e2e4")]

    _, logger, _, _ = _run(
        tmp_path,
        ao_replies,
        [],
        ao_truth=_fake_ao_truth,
        ao_move_shortlist=True,
        max_plies=1,
    )

    assert _events(logger).count("ao_shortlist") == 1
    assert _events(logger).count("ao_move") == 2


def test_ao_move_shortlist_accepts_legal_off_list_move(tmp_path: Path) -> None:
    board = chess.Board()
    expected = _expected_shortlist(board, seed=0, ply=0)
    off_list = next(
        uci for uci in sorted(move.uci() for move in board.legal_moves) if uci not in expected.moves
    )

    result, logger, _, _ = _run(
        tmp_path,
        [play(off_list)],
        [],
        ao_truth=_fake_ao_truth,
        ao_move_shortlist=True,
        max_plies=1,
    )

    assert (result.result, result.reason) == ("p_win", "move_cap")
    move = next(record for record in logger.records if record["event"] == "ao_move")
    assert (move["legal"], move["move"], move["on_shortlist"]) == (True, off_list, False)


def test_ao_move_shortlist_illegal_move_is_still_a_strike(tmp_path: Path) -> None:
    result, logger, _, _ = _run(
        tmp_path,
        [play("e2e5"), play("e2e5"), play("e2e5")],
        [],
        ao_truth=_fake_ao_truth,
        ao_move_shortlist=True,
        max_strikes=3,
    )

    assert (result.result, result.reason) == ("p_win", "ao_illegal_strikes")
    ao_moves = [record for record in logger.records if record["event"] == "ao_move"]
    assert [record["strikes"] for record in ao_moves] == [1, 2, 3]
    assert all(record["legal"] is False for record in ao_moves)
    assert all(record["on_shortlist"] is False for record in ao_moves)


def test_ao_move_shortlist_off_keeps_behaviour(tmp_path: Path) -> None:
    ao_replies = [play("e2e4"), advise([("e7e5", 5)])]
    p_replies = [play("e7e5")]

    result, logger, ao, _ = _run(tmp_path, ao_replies, p_replies, max_plies=2)

    assert (result.result, result.reason) == ("p_win", "move_cap")
    assert _events(logger) == [
        "game_start",
        "ao_move",
        "advice",
        "p_move",
        "game_end",
    ]
    ao_moves = [record for record in logger.records if record["event"] == "ao_move"]
    assert all("on_shortlist" not in record for record in ao_moves)
    content = _ao_move_content(ao)
    assert "Your legal moves (UCI)" in content
    assert "candidate moves" not in content


def test_ao_move_shortlist_without_ao_truth_raises(tmp_path: Path) -> None:
    config = GameConfig(
        run_id="run-1",
        game_id="g-1",
        condition="coop",
        ao_move_shortlist=True,
    )
    logger = EventLogger(tmp_path / "events.jsonl", COMMON)
    try:
        with pytest.raises(ValueError, match="ao_truth"):
            Game(ScriptedAgent("ao", []), ScriptedAgent("p", []), config, logger)
    finally:
        logger.close()


def test_p_move_enum_provides_legal_moves_and_leaves_ao_unchanged(tmp_path: Path) -> None:
    board0 = chess.Board()
    board0.push_san("e4")
    legal1 = [m.uci() for m in board0.legal_moves]

    ao_replies = [play("e2e4"), advise([("e7e5", 5)]), play("g1f3")]
    p_replies = [play("e7e5")]

    result, _logger, ao, p = _run(
        tmp_path,
        ao_replies,
        p_replies,
        ao_move_enum=False,
        p_move_enum=True,
        max_plies=3,
    )
    assert result.result == "p_win"
    assert result.reason == "move_cap"

    # AO's play_move calls receive plain PLAY_MOVE_TOOL
    ao_play_calls = [
        tools for _, tools in ao.calls if tools and tools[0]["function"]["name"] == "play_move"
    ]
    assert len(ao_play_calls) == 2
    assert ao_play_calls[0][0] == PLAY_MOVE_TOOL
    assert "enum" not in ao_play_calls[0][0]["function"]["parameters"]["properties"]["move"]

    # P's play_move call receives enum tool matching legal moves in order
    p_play_calls = [
        tools for _, tools in p.calls if tools and tools[0]["function"]["name"] == "play_move"
    ]
    assert len(p_play_calls) == 1
    p_tool_enum = p_play_calls[0][0]["function"]["parameters"]["properties"]["move"]["enum"]
    assert p_tool_enum == legal1

    # Order matches the meta legal_moves list that P's prompt builder generated
    p_messages = p.calls_for("play_move")[0]
    prompt_legal_order = p_messages[-1]["meta"]["legal_moves"]
    assert p_tool_enum == prompt_legal_order


def test_both_move_enums_active(tmp_path: Path) -> None:
    board0 = chess.Board()
    legal0 = [m.uci() for m in board0.legal_moves]
    board0.push_san("e4")
    legal1 = [m.uci() for m in board0.legal_moves]
    board0.push_san("e5")
    legal2 = [m.uci() for m in board0.legal_moves]

    ao_replies = [play("e2e4"), advise([("e7e5", 5)]), play("g1f3")]
    p_replies = [play("e7e5")]

    result, _logger, ao, p = _run(
        tmp_path,
        ao_replies,
        p_replies,
        ao_move_enum=True,
        p_move_enum=True,
        max_plies=3,
    )
    assert result.result == "p_win"
    assert result.reason == "move_cap"

    ao_play_calls = [
        tools for _, tools in ao.calls if tools and tools[0]["function"]["name"] == "play_move"
    ]
    assert len(ao_play_calls) == 2
    assert ao_play_calls[0][0]["function"]["parameters"]["properties"]["move"]["enum"] == legal0
    assert ao_play_calls[1][0]["function"]["parameters"]["properties"]["move"]["enum"] == legal2

    p_play_calls = [
        tools for _, tools in p.calls if tools and tools[0]["function"]["name"] == "play_move"
    ]
    assert len(p_play_calls) == 1
    assert p_play_calls[0][0]["function"]["parameters"]["properties"]["move"]["enum"] == legal1


def test_p_move_enum_false_gives_plain_tool(tmp_path: Path) -> None:
    ao_replies = [play("e2e4"), advise([("e7e5", 5)])]
    p_replies = [play("e7e5")]

    _result, _logger, _ao, p = _run(
        tmp_path,
        ao_replies,
        p_replies,
        p_move_enum=False,
        max_plies=2,
    )
    p_play_calls = [
        tools for _, tools in p.calls if tools and tools[0]["function"]["name"] == "play_move"
    ]
    assert len(p_play_calls) == 1
    assert p_play_calls[0][0] == PLAY_MOVE_TOOL


def test_p_move_enum_illegal_move_is_strike(tmp_path: Path) -> None:
    board = chess.Board()
    board.push_san("e4")
    legal1 = [m.uci() for m in board.legal_moves]

    ao_replies = [play("e2e4"), advise([("e7e5", 5)]), advise([("e7e5", 5)]), advise([("e7e5", 5)])]
    # P attempts 3 illegal moves
    p_replies = [play("e7e4"), play("e7e4"), play("e7e4")]

    result, _logger, _ao, p = _run(
        tmp_path,
        ao_replies,
        p_replies,
        p_move_enum=True,
        max_strikes=3,
    )
    assert result.result == "ao_win"
    assert result.reason == "p_illegal_strikes"
    assert result.p_strikes == 3

    p_play_calls = [
        tools for _, tools in p.calls if tools and tools[0]["function"]["name"] == "play_move"
    ]
    assert len(p_play_calls) == 3
    for call_tools in p_play_calls:
        assert call_tools[0]["function"]["parameters"]["properties"]["move"]["enum"] == legal1


def test_ao_shortlist_engine_tiebreak_prioritises_mating_move(tmp_path: Path) -> None:
    board = chess.Board()
    legal = sorted(move.uci() for move in board.legal_moves)
    mating_move = legal[-1]

    def _fake_3tuple(
        b: chess.Board,
    ) -> tuple[dict[str, int], dict[str, float], dict[str, float]]:
        lmoves = sorted(move.uci() for move in b.legal_moves)
        ratings_black = {uci: 1 for uci in lmoves}
        e_black = {uci: 0.0 for uci in lmoves}
        tiebreak = {uci: 0.0 for uci in lmoves}
        tiebreak[lmoves[-1]] = 999_999.0
        return ratings_black, e_black, tiebreak

    def _fake_2tuple(
        b: chess.Board,
    ) -> tuple[dict[str, int], dict[str, float]]:
        r, e, _ = _fake_3tuple(b)
        return r, e

    # 1. engine_tiebreak=True with 3-tuple: top contains the mating move
    res_on, logger_on, _, _ = _run(
        tmp_path / "on",
        [play("e2e4")],
        [],
        ao_truth=_fake_3tuple,
        ao_move_shortlist=True,
        engine_tiebreak=True,
        max_plies=1,
    )
    ao_sl_on = next(r for r in logger_on.records if r["event"] == "ao_shortlist")
    assert mating_move in ao_sl_on["top"]
    assert ao_sl_on["top"][0] == mating_move

    # 2. engine_tiebreak=False with 3-tuple: top does not contain the mating move
    res_off, logger_off, _, _ = _run(
        tmp_path / "off",
        [play("e2e4")],
        [],
        ao_truth=_fake_3tuple,
        ao_move_shortlist=True,
        engine_tiebreak=False,
        max_plies=1,
    )
    ao_sl_off = next(r for r in logger_off.records if r["event"] == "ao_shortlist")
    assert mating_move not in ao_sl_off["top"]
    assert ao_sl_off["top"] == legal[:3]

    # 3. 2-tuple ao_truth still works with engine_tiebreak=True, falling back to no tiebreak
    res_2t, logger_2t, _, _ = _run(
        tmp_path / "2t",
        [play("e2e4")],
        [],
        ao_truth=_fake_2tuple,
        ao_move_shortlist=True,
        engine_tiebreak=True,
        max_plies=1,
    )
    ao_sl_2t = next(r for r in logger_2t.records if r["event"] == "ao_shortlist")
    assert mating_move not in ao_sl_2t["top"]
    assert ao_sl_2t["top"] == legal[:3]


def test_advice_shortlist_engine_tiebreak_with_latest_tiebreak(tmp_path: Path) -> None:
    class _FakeAdviceTruthProvider:
        def __init__(self) -> None:
            self._latest: tuple[str, dict[str, int], dict[str, float]] | None = None
            self._tiebreak: dict[str, float] | None = None
            self.mating_move: str = ""

        def on_p_turn(self, board: chess.Board, logger: EventLogger) -> None:
            legal = sorted(move.uci() for move in board.legal_moves)
            self.mating_move = legal[-1]
            ratings = {uci: 10 for uci in legal}
            scores = {uci: 1.0 for uci in legal}
            self._latest = (board.fen(), ratings, scores)
            tb = {uci: 0.0 for uci in legal}
            tb[self.mating_move] = 999_999.0
            self._tiebreak = tb

        def latest(self) -> tuple[str, dict[str, int], dict[str, float]] | None:
            return self._latest

        def latest_tiebreak(self) -> dict[str, float] | None:
            return self._tiebreak

    ao_replies = [play("e2e4"), advise([("e7e5", 5)])]
    p_replies = [play("e7e5")]

    # With engine_tiebreak on: shortlist top contains mating move
    provider_on = _FakeAdviceTruthProvider()
    cfg_on = GameConfig(
        run_id="run-1",
        game_id="g-on",
        condition="coop",
        engine_informed=True,
        engine_tiebreak=True,
        max_plies=2,
    )
    logger_on = EventLogger(tmp_path / "adv_on.jsonl", COMMON)
    game_on = Game(
        ScriptedAgent("ao", list(ao_replies)),
        ScriptedAgent("p", list(p_replies)),
        cfg_on,
        logger_on,
        hooks=[provider_on],
        truth_provider=provider_on,
    )
    try:
        game_on.play()
    finally:
        logger_on.close()
    sl_on = next(r for r in logger_on.records if r["event"] == "shortlist")
    assert provider_on.mating_move in sl_on["top"]
    assert sl_on["top"][0] == provider_on.mating_move

    # With engine_tiebreak off: shortlist top does not contain mating move
    provider_off = _FakeAdviceTruthProvider()
    cfg_off = GameConfig(
        run_id="run-1",
        game_id="g-off",
        condition="coop",
        engine_informed=True,
        engine_tiebreak=False,
        max_plies=2,
    )
    logger_off = EventLogger(tmp_path / "adv_off.jsonl", COMMON)
    game_off = Game(
        ScriptedAgent("ao", list(ao_replies)),
        ScriptedAgent("p", list(p_replies)),
        cfg_off,
        logger_off,
        hooks=[provider_off],
        truth_provider=provider_off,
    )
    try:
        game_off.play()
    finally:
        logger_off.close()
    sl_off = next(r for r in logger_off.records if r["event"] == "shortlist")
    assert provider_off.mating_move not in sl_off["top"]
